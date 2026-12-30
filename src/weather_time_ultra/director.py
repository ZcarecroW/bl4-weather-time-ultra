"""Decides what sky and clock should do, and has it done. Who rules the weather, first one wins:
a story that is being told, the player's choice, the lottery, the game.

``tick`` is called many times a second on the game thread. The clock moves in small steps, everything else is looked at once a second
or at once after a click.
"""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable
from typing import Any

from . import settings as s
from .catalog import BARE, LOOKS, MOODS, WORLD, Shown, climate_of, resolve
from .daytime import Clock, Do, Order, clock_text, fraction_of, goes_on, hour_of
from .game import World, file_installed, language
from .helpers import attempt
from .keeper import Keeper, Region
from .lottery import Lottery
from .stories import Teller, _number
from .story_book import BOOK, PALETTES, RELATIVES
from .texts import MOOD_NAMES, NAMES, T

SLOW, STEP, STEP_SCRUB = 1.0, 0.1, 0.04          # seconds between two looks at the world / steps of a moving clock
SAVE_EVERY = 30.0
SAVE_TIME_EVERY = 120.0                          # the clock alone is no reason to write the settings file more often
JOINED_WAIT = 12.0                                # a friend needs some seconds until his sky is there
FREE, HOLD = "free", "hold"


class Director:
    def __init__(self, notice: Callable[[str], None]) -> None:
        self.world, self.keeper, self.clock = World(), Keeper(), Clock()
        self.rng = random.Random()
        self.teller, self.lottery = Teller(BOOK, self.rng, RELATIVES, PALETTES), Lottery(self.rng)
        self.notice = notice
        self.ready = False
        self.played = 0.0                         # seconds in a world the mod controls
        self.mode, self.look = FREE, ""
        self.hold_until = math.inf
        self.file = False
        self.place = ("", "")                     # (sky, base) where the host stands
        self._last = self._slow_at = self._step_at = self._save_at = 0.0
        self._story_at = 0.0
        self._again_at = math.inf
        self._guests = 0
        self._lottery_was_on = False
        self._auto = "en"
        self._loaded = False
        self.natural: float | None = None         # where the game's clock would stand without the mod
        self._last_time: float | None = None      # where it stood last, to go on there
        self._go_on: float | None = None
        self._time_saved_at = 0.0
        self.wishes: list[Callable[[], None]] = []

    # --- words -----------------------------------------------------------------------------------------------------------------------
    @property
    def german(self) -> bool:
        return (s.language.value == "Deutsch") or (s.language.value == "Auto" and self._auto == "de")

    def t(self, key: str, *values: Any) -> str:
        return T[key][self.german].format(*values)

    def name(self, look: str) -> str:
        return (NAMES.get(look) or MOOD_NAMES.get(look) or (look, look))[self.german]

    def say(self, text: str, story: bool = False) -> None:
        if s.messages.value == s.MESSAGES[1] or (s.messages.value == s.MESSAGES[0] and not story):
            self.notice(text)

    # --- start and end ----------------------------------------------------------------------------------------------------------------
    def start(self) -> None:
        self._loaded, self.ready = False, False
        self._last = self._slow_at = 0.0

    def _load(self) -> None:
        """First turn in a world: what was going on when the game was left."""
        self._loaded = True
        self._auto, self.file = language(), file_installed()
        self.keeper.refused.clear()
        saved = s.state.value if isinstance(s.state.value, dict) else {}
        if not s.resume.value:
            saved = {}
            s.freeze.value, s.lottery_on.value, s.stories_on.value = False, False, False
            s.clock.value, s.skip.value = s.clock.default_value, s.skip.default_value
        look = saved.get("look")
        self.mode, self.look = (HOLD, look) if isinstance(look, str) and look in LOOKS else (HOLD if s.region_looks() and saved else FREE, "")
        left = saved.get("left")
        self.hold_until = self.played + _number(left, 1.0, 1e5, 60.0) if left is not None else math.inf
        stood = saved.get("time")
        self._last_time = _number(stood, 0.0, 1.0, 0.5) if stood is not None else None
        frozen = saved.get("frozen")
        self.clock.frozen_at = _number(frozen, 0.0, 1.0, 0.5) if frozen is not None else None
        if s.freeze.value and self.clock.frozen_at is not None:
            self.clock.freeze(self.clock.frozen_at)
        self.teller.load(saved.get("story"), self.played)
        self._plan_story()

    def save(self, time_too: bool = False) -> None:
        if not self._loaded:
            return
        old = s.state.value if isinstance(s.state.value, dict) else {}
        data: dict[str, Any] = {"story": self.teller.save(self.played)}
        if self.mode == HOLD and self.look:
            data["look"] = self.look
            if self.hold_until < math.inf:
                data["left"] = round(max(1.0, self.hold_until - self.played), 1)
        if self.clock.mode == "freeze" and self.clock.frozen_at is not None:
            data["frozen"] = round(self.clock.frozen_at, 6)
        same = data == {key: value for key, value in old.items() if key != "time"}
        if s.carry.value and self._last_time is not None:
            data["time"] = round(self._last_time, 4)
        if not same or (data != old and (time_too or self.played >= self._time_saved_at)):
            self._time_saved_at = self.played + SAVE_TIME_EVERY
            s.state.value = data
            s.state.save()

    def leave(self) -> None:
        """The mod is taken out for good: the clock goes to where it would stand if the mod had never been here."""
        if self.ready and self.world.moved and self.natural is not None:
            attempt("give back the time", self.world.follow, Order(Do.JUMP, self.natural, then_run=True))
        self._loaded = False                      # nothing to remember any more
        self.stop()

    def stop(self) -> None:
        """The mod is switched off: sky and clock go back to the game. The state stays for the next time."""
        self.save(True)
        attempt("free the clock", self.world.run_free)               # first: a clock that stands is the worst thing to leave behind
        if attempt("look at the world", self.world.refresh, otherwise=False):
            attempt("give back the base sky", self.world.set_base, "", 5.0)
            attempt("give back the weather", lambda: self.keeper.give_all_back(self.world.regions(), self.world))
        self.ready = False

    # --- the turns --------------------------------------------------------------------------------------------------------------------
    def tick(self, now: float) -> None:
        dt = min(max(now - self._last, 0.0), 0.5) if self._last else 0.0
        self._last = now
        wishes, self.wishes = self.wishes, []
        if wishes or now >= self._slow_at or (self.ready and self.keeper.busy and now >= self._slow_at - SLOW + 0.1):
            self._slow_at = now + SLOW
            self._look_around()
            if self.ready:
                for wish in wishes:
                    attempt("a wish", wish)
                attempt("weather", self._weather)
        if not self.ready:
            return
        self.played += dt
        if now >= self._step_at:
            passed = min(now - self._step_at + (STEP_SCRUB if self.clock.scrub else STEP), 0.5) if self._step_at else 0.0
            self._step_at = now + (STEP_SCRUB if self.clock.scrub else STEP)
            attempt("time", self._time, passed)
        self.world.push_due(now)
        attempt("light", self.world.light, now)
        if now >= self._save_at:
            self._save_at = now + SAVE_EVERY
            self.save()

    def _look_around(self) -> None:
        was_ready, self.ready = self.ready, self.world.refresh()
        if not self.ready:
            if was_ready:
                self.save(True)                   # the way to another map, to the title screen or out of the game
            return
        if not self._loaded:
            self._load()
        if self.world.new_map:
            self._go_on = self._last_time
            self.keeper.forget()
            self.file = self.file or file_installed()
        if not was_ready:
            self._step_at = 0.0
        if self.world.guests != self._guests:
            if self.world.guests > self._guests:
                self._again_at = self.played + JOINED_WAIT
            self._guests = self.world.guests
        self.keeper.guests = self._guests > 0
        self.place = attempt("where am I", self.world.here, otherwise=(self.world.sky, ""))

    # --- time -------------------------------------------------------------------------------------------------------------------------
    def _options_to_clock(self, now: float) -> None:
        clock = self.clock
        clock.day_length = self.world.day_length
        clock.day_speed, clock.night_speed = s.number(s.day_speed), s.number(s.night_speed)
        clock.loop_from, clock.loop_to, clock.loop_speed = s.number(s.loop_from), s.number(s.loop_to), s.number(s.loop_speed)
        clock.scrub_hours = s.number(s.scrub)
        clock.skip = s.SKIPS.get(s.skip.value, "none")
        if s.freeze.value:
            if clock.mode != "freeze":
                clock.freeze(now)
        else:
            clock.mode = s.CLOCKS.get(s.clock.value, "game")
        clock.story = self.teller.time if self.teller.telling else None

    def _time(self, dt: float) -> None:
        if (now := self.world.time) is None:
            return
        self.natural = now if self.natural is None or not self.world.moved else (self.natural + dt / self.world.day_length) % 1.0
        self._options_to_clock(now)
        if self._go_on is not None:
            before, self._go_on = self._go_on, None
            if s.carry.value and self.clock.mode in ("game", "speed") and goes_on(now, before):
                self.clock.go(before)
                now = before
        self._last_time = now
        local = time.localtime()
        order = self.clock.step(now, dt, local.tm_hour + local.tm_min / 60.0 + local.tm_sec / 3600.0)
        if self.world.follow(order):
            self.keeper.again()                   # the jump made the game draw a new weather
            attempt("weather", self._weather)

    # --- weather ----------------------------------------------------------------------------------------------------------------------
    @property
    def ruling(self) -> str:
        """The look or mood that rules now, empty when the game decides."""
        if self.teller.telling:
            return self.teller.look
        if self.mode == HOLD:
            return self.look
        return self.lottery.current if s.lottery_on.value else ""

    def _wanted(self, region: Region) -> Shown | None:
        climate = climate_of(region.sky, region.base)
        look = self.ruling
        if self.mode == HOLD and not self.teller.telling and region.sky == WORLD:
            look = s.region_looks().get(climate, look)
        return resolve(look, region.sky, climate, bool(s.world_logic.value), self.file) if look else None

    def _weather(self) -> None:
        if self.played >= self.hold_until and self.mode == HOLD:
            self.mode, self.look, self.hold_until = FREE, "", math.inf
        self._stories()
        self._lottery()
        look = LOOKS.get(self.ruling)
        base = look.base if look is not None and self.world.sky == WORLD else ""
        fade = self.teller.fade if self.teller.telling else s.number(s.fade)
        if self.world.set_base(base, fade):
            self.keeper.forget()                  # other zones, other lists: ask afresh
        if self.played >= self._again_at:
            self._again_at = math.inf             # a friend has arrived
            self.keeper.again()
            self.world.push()
        self.keeper.step(self.played, [(region, self._wanted(region)) for region in self.world.regions()], fade, self.world)

    def _lottery(self) -> None:
        on = bool(s.lottery_on.value)
        if on and not self._lottery_was_on and self.mode == HOLD:
            self.mode, self.look = FREE, ""       # whoever switches the lottery on wants to see it
        if on and self.mode == FREE and not self.teller.telling:
            self.lottery.step(s.ticket_counts(), (s.number(s.lottery_from), s.number(s.lottery_to)), self.played, bool(s.lottery_order.value))
        if not on:
            self.lottery.current = ""
        self._lottery_was_on = on

    # --- stories ----------------------------------------------------------------------------------------------------------------------
    def _plan_story(self) -> None:
        self._story_at = self.played + 60.0 * s.number(s.quiet) * self.rng.uniform(0.6, 1.45)

    @property
    def climate(self) -> str:
        return climate_of(*self.place)

    @property
    def hour(self) -> float:
        now = self.world.time
        return hour_of(now) if now is not None else 12.0

    def _stories(self) -> None:
        if self.teller.telling:
            self.teller.step(self.played)
            if not self.teller.telling:
                self._plan_story()
            return
        if not s.stories_on.value or self.mode == HOLD or self.played < self._story_at:
            if self._story_at - self.played > 90.0 * s.number(s.quiet) + 60.0:
                self._plan_story()                # the slider was turned down
            return
        if self.climate == BARE and s.world_logic.value and not self.file:
            self._plan_story()                    # nothing to tell under a sky without weather
            return
        self.tell(None, asked=False)

    def tell(self, name: str | None, asked: bool = True) -> None:
        story = BOOK.get(name) if name else self.teller.pick(s.told_themes() or set(s.themes), self.hour, self.climate)
        if story is None:
            self._plan_story()
            return
        self.teller.begin(story, self.played)
        self.say(story.whisper[self.german] if not asked else f"{story.title[self.german]}: {story.whisper[self.german]}", story=not asked)

    def end_story(self) -> None:
        if self.teller.telling:
            self.teller.stop()
            self._plan_story()
            self.say(self.t("m_story_off"))

    # --- what the player asks for -----------------------------------------------------------------------------------------------------
    def choose(self, look: str, climate: str = "") -> None:
        """A weather for the whole world, or for one region of the open world."""
        if look not in LOOKS:
            return
        self.teller.stop()
        self._plan_story()
        combo = LOOKS[look].base
        if climate and not combo:
            s.regions.value = {**s.region_looks(), climate: look}
            s.regions.save()
            if self.mode != HOLD:
                self.look = ""
        else:
            if s.region_looks():
                s.regions.value = {}
                s.regions.save()
            self.look = look
        self.mode = HOLD
        keep = s.number(s.minutes)
        self.hold_until = self.played + 60.0 * keep if keep else math.inf
        hour = LOOKS[look].hour
        if hour is not None and self.world.sky == WORLD and self.clock.mode in ("game", "speed", "freeze"):
            self.clock.go(fraction_of(hour))
        self._explain(look, climate)

    def _explain(self, look: str, climate: str) -> None:
        sky = WORLD if climate else self.place[0]
        shown = resolve(look, sky, climate or self.climate, bool(s.world_logic.value), self.file)
        if shown is None:
            self.say(self.t("m_nothing"))
        elif LOOKS[look].needs_file and not self.file:
            self.say(self.t("m_no_file", self.name(look), self.layer_name(shown.layer)))
        elif shown.look != look:
            self.say(self.t("m_instead", self.name(look), self.name(shown.look) if shown.look else self.layer_name(shown.layer)))
        else:
            self.say(self.t("m_weather", self.name(look)))

    def layer_name(self, layer: str) -> str:
        """The player's word for a layer of the game."""
        for look in LOOKS.values():
            if layer and layer in (look.layer, *look.twins.values()) and not look.base:
                return self.name(look.name)
        return layer or self.t("game_weather")

    def free(self) -> None:
        """The game decides again."""
        self.teller.stop()
        self._plan_story()
        self.mode, self.look, self.hold_until = FREE, "", math.inf
        s.lottery_on.value = False
        if s.region_looks():
            s.regions.value = {}
        s.state.save()
        self.say(self.t("m_free"))

    def surprise(self) -> None:
        climate, sky = self.climate, self.place[0]
        fitting = [name for name, look in LOOKS.items() if name != self.look and not (look.needs_file and not self.file)
                   and (shown := resolve(name, sky, climate, bool(s.world_logic.value), self.file)) is not None and shown.look == name]
        if fitting:
            self.choose(self.rng.choice(fitting))
        else:
            self.say(self.t("m_nothing"))

    def step_through(self, way: int) -> None:
        names = list(LOOKS)
        place = names.index(self.look) if self.look in names else -1 if way > 0 else 0
        self.choose(names[(place + way) % len(names)])

    def draw(self) -> None:
        self.teller.stop()
        self.mode, self.look = FREE, ""
        s.lottery_on.value = self._lottery_was_on = True
        if name := self.lottery.draw(s.ticket_counts(), (s.number(s.lottery_from), s.number(s.lottery_to)), self.played,
                                     bool(s.lottery_order.value)):
            self.say(self.t("m_lottery", self.name(name)))

    def toggle_freeze(self) -> None:
        now = self.world.time
        if now is None:
            return
        s.freeze.value = not s.freeze.value
        if s.freeze.value:
            self.clock.freeze(now)
            self.say(self.t("m_frozen", clock_text(now)))
        else:
            self.say(self.t("m_running"))
        self.save()

    def set_hour(self, hour: float) -> None:
        if self.clock.mode == "real":
            s.clock.value = s.clock.default_value # a chosen time and the real clock exclude each other
            self.clock.mode = "game"
        self.clock.go(fraction_of(hour))
        self.say(self.t("m_time", clock_text(fraction_of(hour))))

    def drag(self, hour: float | None) -> None:
        """The player pulls the sun along the time bar; None: he let go."""
        if hour is None:
            self.clock.drag = None
            return
        if self.clock.mode in ("real", "loop"):
            s.clock.value, self.clock.mode = s.clock.default_value, "game"
        self.clock.drag = fraction_of(min(hour, 23.99))

    def day_or_night(self) -> None:
        self.set_hour(22.0 if 6.0 <= self.hour < 20.0 else 8.0)

    # --- for the window -----------------------------------------------------------------------------------------------------------------
    def status(self) -> str:
        if not self.ready:
            return self.t("not_here") if self.world.host else self.t("not_host")
        if self.teller.telling and self.teller.story is not None:
            text = self.t("now_story", self.teller.story.title[self.german]) + f" - {self.name(self.teller.look)}"
        elif self.mode == HOLD:
            parts = [self.name(self.look)] if self.look else []
            parts += [f"{self.name(look)}" for look in s.region_looks().values()]
            text = ", ".join(parts)
            if self.hold_until < math.inf:
                text += ", " + self.t("left", math.ceil((self.hold_until - self.played) / 60.0))
        elif s.lottery_on.value and self.lottery.current:
            text = self.t("now_lottery", self.name(self.lottery.current)) + ", " + self.t(
                "left", max(0, math.ceil((self.lottery.until - self.played) / 60.0)))
        else:
            text = self.t("game_weather")
        guests = f"   |   {self.t('guests', self._guests)}" if self._guests else ""
        return f"{self.t('now')}: {text}{guests}"


assert set(MOODS) == set(MOOD_NAMES)
