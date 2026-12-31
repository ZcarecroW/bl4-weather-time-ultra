"""Decides what sky and clock should do, and has it done. Who rules the weather, first one wins:
a story that is being told, the player's choice, the lottery, the quiet stretch between two stories, the game.

``tick`` is called many times a second on the game thread. The clock moves in small steps, everything else is looked at once a second
or at once after a click.
"""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable, Iterable
from typing import Any

from . import letters, wonders
from . import settings as s
from .catalog import GLIMMERS, HALL, LOOKS, MOODS, WORLD, Look, Shown, climate_of, look_of, resolve, tells
from .cover import NATURE, UNTOUCHED, Cover, brings
from .daytime import Clock, Do, Order, clock_text, fraction_of, goes_on, hour_of, is_night
from .game import LEAP, World, file_installed, file_of_another_version, language
from .helpers import attempt
from .keeper import Keeper, Region
from .lottery import Lottery
from .rules import Question, Rules
from .stories import Story, Teller, _number
from .story_book import BOOK, MILD, PALETTES, RARE, RELATIVES, STRONG
from .tints import veil_of
from .words import LANGUAGES, Words, tongue

SLOW, STEP, STEP_SCRUB = 1.0, 0.1, 0.04          # seconds between two looks at the world / steps of a moving clock
PAUSE_EVERY = 0.25                                # between two looks whether the game is paused
WITH_THE_LEAP = 1.0                               # seconds: a weather that comes together with another time of day
GROUND_HURRIES, GROUND_MOVES, GROUND_GROWS, GROUND_CALM = 0.05, 0.1, 0.2, 0.5             # the same for what lies on the ground: while the sky changes, while it settles
SAVE_EVERY, SAVE_LATEST = 60.0, 600.0            # seconds: writing a file takes 1 to 4 ms, ten times longer than anything else here. So it waits for a pause, or for
#                                                  something the player does; without either it is done after the second time all the same
GENTLE_SCRUB = 1.15                              # hours per second: so fast at most under a weather whose light breathes. More than three changes a second
#                                                   can harm people with photosensitive epilepsy; an hour of the morning is 450 seconds of the day
MELTS, RUSH = 40.0, 5.0                          # what lies on the ground needs time to melt: a change takes twice as long then, up to so many seconds.
#                                                   Whoever wants it quicker than that gets it
QUICKEST = 8.0                                   # seconds: no change of weather in a story is shorter, also in the wild ones
LOOK_AGAIN = 60.0                                 # when no story fits the place and the time
DRESS_AGAIN = 60.0                                # a weather that has become an everyday one is changed at most this often
VEIL_AGAIN = 60.0                                 # seconds between two reminders of the colour over the picture of friends
TRAVELS = 180.0                                   # so long friends may take to follow to another map
RACING = 0.2                                      # so much of a day during one weather: it has to look good by day and by night
TRIES = 3                                         # seconds in which the base sky waits for a weather that the game does not take back
JOINED_WAIT = 12.0                                # a friend needs some seconds until his sky is there
FREE, HOLD = "free", "hold"


class Director:
    def __init__(self, notice: Callable[[str], None]) -> None:
        self.world, self.keeper, self.clock, self.cover = World(), Keeper(), Clock(), Cover()
        self._ground_at = self._ground_was = self._ground_soon = 0.0
        self._ground_idle = self._ground_laid = False
        self.hurries = False                      # snow or sand comes or goes just now: that needs more turns than anything else
        self.rng = random.Random()
        self.teller, self.lottery = Teller(BOOK, self.rng, RELATIVES, PALETTES, STRONG, MILD, RARE), Lottery(self.rng)
        self._under = ("", "", "")                # (look, base sky below it, climate of the host) for friends without the weather file
        self._veiled: tuple[Any, float] = (None, 0.0)                        # colour and strength of the veil over their picture
        self._veil_next: tuple[float, Any, float] | None = None              # when the next colour begins, and which
        self._veil_again = 0.0
        self._veil_left = 0.0                     # until then it may still lie over the picture of friends from the map before
        self.teller.finer, self.teller.wardrobe = self._finer, frozenset(LOOKS)
        self.lull, self._lull_fade = "", 45.0     # the special sky of a quiet stretch, empty when there is none
        self._lull_until = self._dress_at = 0.0
        self._shown_lately: list[str] = []
        self.told = 0.0                           # seconds that stories go by: play time, faster or slower if the player wants that
        self.notice = notice
        self.ready = False
        self.played = 0.0                         # seconds in a world the mod controls
        self.mode, self.look = FREE, ""
        self.hold_until = math.inf
        self.file = False
        self._hour_later: float | None = None     # the time of day of a combination that is not there yet
        self.old_file = False                     # it does not belong to this version of the mod
        self.place = ("", "")                     # (sky, base) where the host stands
        self._last = self._slow_at = self._step_at = self._save_at = 0.0
        self._story_at = self._pause_at = self._lost_at = 0.0
        self._tries = 0                           # so often what was left has been tried after switching off, see pay
        self._stumbled = 0.0                      # the last look at the world was refused: until then there is no other one
        self._planned_for: tuple[bool, float] | None = None
        self._again_at = math.inf
        self._guests = 0
        self._players: frozenset[int] = frozenset()
        self._lottery_was_on = False
        self.t = Words()
        self.game_language, self._asked_language = "en", None
        self.rules = Rules(self)
        self._told: list[str] | None = None       # while a wish is carried out: what was said about it
        self._loaded = False
        self.natural: float | None = None         # where the game's clock would stand without the mod
        self._off_at: float | None = None         # since then the mod is switched off or had no turn, and that clock goes on;
        self._stood: float | None = None          # and where the game's own stood when it was switched off
        self._last_time: float | None = None      # where it stood last, to go on there
        self._go_on: float | None = None
        self._decided = False                     # the player has done something since the last time it was written
        self._in_a_menu = False                   # with friends the game goes on behind it, but nobody sees a frame that takes longer
        self.wishes: list[Callable[[], None]] = []

    # --- words -----------------------------------------------------------------------------------------------------------------------
    def speak(self) -> bool:
        """The language the player has set, or that of the game. True when it has changed."""
        self.game_language, self._asked_language = tongue(language()), s.language.value
        wanted = next((code for code, name in LANGUAGES.items() if name == s.language.value), self.game_language)
        letters.use(wanted)
        return self.t.speak(wanted)

    def name(self, look: str) -> str:
        """The player's word for a look or a mood."""
        return self.t(("mood." if look in MOODS else "look.") + look)

    def title(self, story: str) -> str:
        return self.t("story." + story)

    def region_name(self, climate: str) -> str:
        return self.t("region." + climate)

    def chosen_names(self) -> str:
        """The weather or weathers the player has chosen."""
        return ", ".join(dict.fromkeys(self.name(look) for look in (self.look, *s.region_looks().values()) if look)) or self.t("game_weather")

    def shown_name(self, shown: Shown | None) -> str:
        if shown is None:
            return self.t("own_weather")
        return self.name(shown.look) if shown.look else self.layer_name(shown.layer)

    @property
    def file_says(self) -> str:
        """The key of the words for the weather file."""
        return "file.no" if not self.file else "file.old" if self.old_file else "file.yes"

    def say(self, text: str, story: bool = False) -> None:
        if self._told is not None:
            self._told.append(text)
        elif s.messages.value == s.MESSAGES[1] or (s.messages.value == s.MESSAGES[0] and not story):
            self.notice(text)

    def wish(self, question: Question | None) -> None:
        """Without a window nobody can be asked: the wish counts, and one message says what came of it and what gave way."""
        if question is None:
            self.say(self.t("say.nothing"))
            return
        self._told = []
        try:
            question.answer()
        finally:
            told, self._told = self._told, None
        if told or question.changes:
            self.say("\n".join((told[-1] if told else question.title, *(change.text for change in question.changes))))

    def make_way(self, question: Question) -> None:
        """Only what has to give way, for a wish that is carried out bit by bit."""
        if question.changes:
            for change in question.changes:
                change.do()
            self.say("\n".join(change.text for change in question.changes))

    def keep_favourite(self, place: int) -> None:
        """The weather one sees now gets a place among the favourites, whoever has decided about it."""
        look = self.seen
        if look:
            s.put(s.favourites, [look if i == place else s.favourite(i) for i in range(4)])
            self.say(self.t("say.kept", place + 1, self.name(look)))
        else:
            self.say(self.t("game_weather"))

    # --- start and end ----------------------------------------------------------------------------------------------------------------
    def start(self) -> None:
        self._loaded, self.ready = False, False
        self._last = self._slow_at = self._ground_at = self._ground_was = self._stumbled = 0.0
        self.cover.forget()
        self.hurries = False
        self.wishes.clear()                       # a key pressed while the mod was off,
        self.clock.jump_to = self.clock.drag = self._hour_later = None       # or a time that was asked for in a pause before

    def _load(self) -> None:
        """First turn in a world: what was going on when the game was left."""
        self._loaded, self._save_at = True, self._last + SAVE_EVERY          # nothing has changed yet
        self._plan_story()                        # first: whatever follows, a story does not begin at once
        attempt("language", self.speak)
        self.file, self.old_file = file_installed(), file_of_another_version()
        self.keeper.refused.clear()
        saved = s.state.value if isinstance(s.state.value, dict) else {}
        if not s.resume.value:
            saved = {key: value for key, value in saved.items() if key == "time"}     # "The day goes on" has a switch of its own
            s.freeze.value, s.lottery_on.value, s.regions.value = False, False, {}
            s.clock.value, s.skip.value = s.clock.default_value, s.skip.default_value
        look = saved.get("look")
        if saved.get("held") is False:
            s.regions.value = {}
        self.mode, self.look = (HOLD, look) if isinstance(look, str) and look in LOOKS else (HOLD if s.region_looks() and saved else FREE, "")
        self._lottery_was_on = bool(s.lottery_on.value)                       # it was not switched on just now: a weather of the player stays
        left = saved.get("left")
        self.hold_until = self.played + _number(left, 1.0, 1e5, 60.0) if left is not None else math.inf
        stood = saved.get("time")
        self._last_time = _number(stood, 0.0, 1.0, 0.5) if stood is not None else None
        frozen = saved.get("frozen")
        self.clock.frozen_at = _number(frozen, 0.0, 1.0, 0.5) if frozen is not None else None
        if s.freeze.value and self.clock.frozen_at is not None:
            self.clock.freeze(self.clock.frozen_at)
        self.teller.stay, self.lull = s.number(s.stay), ""
        self._lull_until = self._dress_at = 0.0
        self.teller.load(saved.get("story"), self.told)
        self.lottery.load(saved.get("drawn"), s.ticket_counts(), self.played)

    def save(self) -> bool:
        """True when the settings file was written."""
        if not self._loaded:
            return False
        old = s.state.value if isinstance(s.state.value, dict) else {}
        data: dict[str, Any] = {"story": self.teller.save(self.told), "held": self.mode == HOLD}
        if self.mode == HOLD:
            if self.look:
                data["look"] = self.look
            if self.hold_until < math.inf:
                data["left"] = round(max(1.0, self.hold_until - self.played), 1)
        if self.clock.mode == "freeze" and self.clock.frozen_at is not None:
            data["frozen"] = round(self.clock.frozen_at, 6)
        if s.lottery_on.value and self.lottery.current:
            data["drawn"] = [self.lottery.current, self.lottery_left()]
        if s.carry.value and self._last_time is not None:
            data["time"] = round(self._last_time, 4)
        if data == old:
            return False
        s.state.value = data
        s.state.save()
        return True

    def leave(self, now: float) -> None:
        """The mod is taken out for good: the clock goes to where it would stand if the mod had never been here. Also when it was only
        switched off until now: the game's clock went on from where the mod had put it."""
        without_body = not self.ready
        if self.world.moved and self.natural is not None and (self.ready or self._sky_there()):
            if without_body and self._lost_at and self._off_at is None:
                self._off_at = self._lost_at
            if self.world.new_map:
                self._stood = None                # that was the clock of another map
            attempt("give back the time", self.world.follow, Order(Do.JUMP, self._natural_now(now), then_run=True))
        self._loaded = False                      # nothing to remember any more
        self.stop()

    def _sky_there(self) -> bool:
        """Also while the host has no body."""
        return attempt("look at the world", self.world.refresh, otherwise=False) or attempt("look at the sky", self.world.still_there, otherwise=False)

    def _natural_now(self, now: float) -> float:
        """``natural``, together with the time the mod was switched off. Then the game's clock was its own, and it stands in the menus: what counts is
        how far it has come. When it has come further than it can have gone, a mission has set it, as it would have without the mod."""
        gone, self._off_at = max(now - self._off_at, 0.0) if self._off_at is not None else 0.0, None
        way, stood, self._stood = gone / self.world.day_length, self._stood, None
        if stood is not None and (clock := self.world.time) is not None:
            most, way = way + LEAP, max((clock - stood + LEAP) % 1.0 - LEAP, 0.0)
            if way > most:
                self.natural = clock
                return clock
        self.natural = ((self.natural or 0.0) + way) % 1.0
        return self.natural

    def stop(self) -> None:
        """The mod is switched off: sky and clock go back to the game. The state stays for the next time."""
        self._tries = 0
        attempt("remember", self.save)
        attempt("free the clock", self.world.run_free)               # first: a clock that stands is the worst thing to leave behind
        if self._sky_there():
            if self.keeper.out_of_reach(attempt("read the regions", self.world.regions, otherwise=())):              # nobody will be there to give it back later
                attempt("let the game draw", self.world.draw_everywhere)
            # the weather before the base sky: afterwards the regions have other lists, and ours would stay in the old ones
            regions = attempt("read the regions", self.world.regions)
            if regions is not None and attempt("give back the weather", self._give_back, regions, otherwise=False):
                self.keeper.forget()
                attempt("give back the base sky", self.world.set_base, "", 5.0)
            elif regions is not None:             # see pay. A region that is not loaded has got another weather with the leap
                self.keeper.forget_all_but({region.key for region in regions})
        elif not self.world.host or not self.world.same_map():
            self.keeper.forget()                  # what is noted there belongs to another map: as a guest nothing may be asked of this one
        attempt("give back the ground", self.world.lay, UNTOUCHED)
        self.cover.forget()
        self._under = "", "", ""
        self._lift_the_veil()
        if self._off_at is None:                  # else nobody has looked at the clock since the last time: what was noted then still counts
            if self.ready or not self._lost_at:
                self._off_at, self._stood = self._last or None, attempt("read the clock", lambda: self.world.time)
            else:
                self._off_at = self._lost_at      # without a body the mod had no turn since then
        self.ready = False

    def _give_back(self, regions: Iterable[Region]) -> bool:
        self.keeper.give_all_back(regions, self.world)
        return True

    @property
    def owes(self) -> bool:
        """The mod is off, and something still belongs to the game: a region was not loaded, or the game has refused a call in that very moment."""
        return self.world.keeps_something or bool(self.keeper.slots)

    def pay(self) -> bool:
        """Only while the mod is off, once a second: tries again. True: nothing is left to do."""
        if not self.world.same_map():             # that map is gone, and everything with it
            self.keeper.forget()
            return True
        if self.world.holds_the_clock:
            self.world.run_free()
        if self.keeper.slots or self.world.base:                             # in the same order as in stop
            self._tries += 1
            self.world.refresh_zones()
            if self._tries <= TRIES:
                self._give_back(self.world.regions())
            else:                                 # the weather is not to be had: then at least the sky itself goes back
                attempt("give back the weather", lambda: self._give_back(self.world.regions()))
            self.keeper.forget()
            self.world.set_base("", 5.0)
        self.world.lay(UNTOUCHED)
        return self.world.give_back_late()

    # --- the turns --------------------------------------------------------------------------------------------------------------------
    def tick(self, now: float) -> None:
        dt = min(max(now - self._last, 0.0), 0.5) if self._last else 0.0
        self._last = now
        if now >= self._slow_at or now >= self._stumbled and (self.wishes or self.ready and now >= self._slow_at - SLOW + 0.1 and self.keeper.due(self.played)):
            self._slow_at = self._stumbled = now + SLOW                      # if the game refuses this look, the next one comes in a second, and the wishes wait for it
            self._look_around()
            self._stumbled = 0.0
            wishes, self.wishes = self.wishes, []
            self._decided = self._decided or bool(wishes)
            self._in_a_menu = self.ready and now >= self._save_at and attempt("look for a menu", self.world.in_a_menu, otherwise=False)
            if self.ready:
                for wish in wishes:
                    attempt("a wish", wish)
                attempt("weather", self._weather)
            elif wishes:
                self.say(self.status())           # a guest, or nothing to control: a key that does nothing at all looks broken
        if not self.ready:
            if self.world.watches:                # a guest: the weather is the host's, but it falls on this PC's ground
                attempt("the ground", self._ground, now)
            else:
                self.hurries = False
            return
        if now >= self._pause_at:
            self._pause_at = now + PAUSE_EVERY
            attempt("pause", self.world.look_for_pause)
        if not (self.world.paused or self.world.photo):                      # nothing changes by itself in a menu, or before a photo is taken
            self.played += dt
            self.told += dt * self.story_pace
        if now >= self._step_at:
            passed = min(now - self._step_at + (STEP_SCRUB if self.clock.scrub else STEP), 0.5) if self._step_at else 0.0
            self._step_at = now + (STEP_SCRUB if self.clock.scrub else STEP)
            attempt("time", self._time, passed)
        self.world.push_due(now)
        attempt("light", self.world.light, now)
        attempt("the ground", self._ground, now)
        if now >= self._save_at and (self._decided or self.world.paused or self._in_a_menu or now >= self._save_at + SAVE_LATEST - SAVE_EVERY):
            self._save_at, self._decided = now + SAVE_EVERY, False
            self.save()

    def _look_around(self) -> None:
        was_ready, self.ready = self.ready, self.world.refresh()
        if not self.ready:
            if was_ready:
                self._lost_at = self._last
                self.save()                       # the way to another map, to the title screen or out of the game
            if self.world.watches:
                self.place = attempt("where am I", self.world.here, otherwise=(self.world.sky, ""))
            return
        if not self._loaded:
            attempt("remember", self._load)
        if s.language.value != self._asked_language:                         # changed in the SDK's menu
            attempt("language", self.speak)
        if self.world.new_map:
            self._stood = None
            if self.world.sky != WORLD:
                self._hour_later = None           # there are no combinations here
            if self._veiled[0] is not None or self._veil_next is not None:       # most likely every player has a new camera on the new map
                self._veil_left = self.played + TRAVELS
            self._veiled, self._veil_next, self._under, self._veil_again = (None, 0.0), None, ("", "", ""), self.played + JOINED_WAIT
            self._go_on = self._last_time
            self.keeper.forget()
            self.file = self.file or file_installed()
        if not was_ready:
            self._step_at = 0.0
            self.world.looked_away(self._last - self._lost_at)
            if self._lost_at and self._off_at is None and not self.world.new_map:
                self._off_at = self._lost_at      # without a body the mod had no turn, but the world went on
        # one more, or somebody else: one can leave and another one join between two looks
        if self.world.guests > self._guests or self._players and self.world.players - self._players and not self.world.new_map:
            self._again_at = self.played + JOINED_WAIT
            self._veil_again = min(self._veil_again, self._again_at)
            self.world.friend_comes()
        self._guests, self._players = self.world.guests, self.world.players
        self.keeper.guests, self.keeper.scene = self._guests > 0, self.world.scene
        self.place = self.world.spot = attempt("where am I", self.world.here, otherwise=(self.world.sky, ""))

    # --- the ground -------------------------------------------------------------------------------------------------------------------
    def _ground(self, now: float) -> None:
        """Lets snow and sand settle slowly on this PC, whoever has asked for the weather."""
        if now < self._ground_at and not (self._ground_idle and self.world.soft) or self.ready and self.world.paused:
            return                                # but as soon as a weather is asked for it is no time to doze
        world, cover = self.world, self.cover
        passed, self._ground_was = min(now - self._ground_was, 0.5), now                 # after a while without a body it goes on, it does not catch up
        self._ground_at, self.hurries = now + 2.0, False                     # after an error the next try comes later
        if (settles := s.number(s.settle)) <= 0.0:
            world.lay(UNTOUCHED)                  # as the game does it
            cover.forget()
            return
        if world.ground is None:
            cover.forget()
            self._ground_laid = False
        if (types := world.types()) is None:
            return
        leapt, home = now < self._ground_soon, NATURE.get(climate_of(self.place[0], world.home or self.place[1]))
        if leapt or not self._ground_laid or not cover.rests(types, home):
            self._ground_laid = False             # as long as the game has not taken all of it
            world.lay(cover.step(types, home, passed, settles, leapt))
            self._ground_laid = True
        calm = GROUND_GROWS if cover.grows else GROUND_CALM
        self._ground_idle = not (cover.moves or cover.hurries or self.ready and world.soft)
        self.hurries = leapt or not self._ground_idle
        self._ground_at = now + (0.0 if leapt else GROUND_HURRIES if cover.hurries else GROUND_MOVES if cover.moves or self.ready and world.soft else calm)

    def _has_to_melt(self) -> bool:
        """Something lies here that does not belong here, and the weather that is wanted now does not bring it."""
        if not self.cover.foreign or (region := next((region for region in self.world.regions() if region.key == self.place), None)) is None:
            return False
        wanted = self._wanted(region)
        return bool(self.cover.foreign - (brings(wanted.layer) if wanted is not None else frozenset()))

    def ground_says(self) -> str:
        """For the report of the console command."""
        if s.number(s.settle) <= 0.0:
            return "as the game does it (switched off in the settings)"
        if not self.world.ground_free:
            return "left alone: somebody else has changed it, or the game has"
        types, settled = self.world.types() or (), self.cover.settled
        return ", ".join(f"{name} {value:.2f}" + (f" ({settled[kind]:.0%} settled)" if kind in settled else "")
                         for kind, (name, value) in enumerate(zip(("sand", "rain", "snow", "ash"), types, strict=False))) or "-"

    # --- time -------------------------------------------------------------------------------------------------------------------------
    @property
    def _glimmers(self) -> bool:
        """Whether the light of the weather that the host sees swings. By its layer: one region can have a weather of its own, and the world logic can
        make another weather of a wish."""
        slot = self.keeper.slots.get(self.place)
        return self.file and slot is not None and slot.asked in GLIMMERS

    def _options_to_clock(self, now: float) -> None:
        clock = self.clock
        clock.day_length = self.world.day_length
        clock.day_speed, clock.night_speed = s.number(s.day_speed), s.number(s.night_speed)
        clock.loop_from, clock.loop_to, clock.loop_speed = s.number(s.loop_from), s.number(s.loop_to), s.number(s.loop_speed)
        if clock.scrub:
            clock.scrub_hours = min(s.number(s.scrub), GENTLE_SCRUB) if self._glimmers else s.number(s.scrub)
        clock.skip = s.skip_part()
        if s.freeze.value:
            if clock.mode != "freeze":
                clock.freeze(now)
        else:
            clock.mode = s.clock_mode()
        # first the weather arrives, at the natural pace of the clock; then the story does something with it
        clock.soft = self.world.soft
        clock.story = self.teller.time if self.teller.telling and not clock.soft else None

    @staticmethod
    def _hour_of_this_pc() -> float:
        local = time.localtime()
        return local.tm_hour + local.tm_min / 60.0 + local.tm_sec / 3600.0

    def _time(self, dt: float) -> None:
        if self.world.in_a_scene() or self.world.paused or (now := self.world.time) is None:
            return                                # a cutscene, a photo, a pause: whatever is wished for waits until it is over
        if self.natural is None or not self.world.moved:
            self.natural, self._off_at, self._stood = now, None, None
        else:
            self.natural = (self._natural_now(self._last) + dt / self.world.day_length) % 1.0
        self._options_to_clock(now)
        if self._go_on is not None:
            before, self._go_on = self._go_on, None
            if s.carry.value and self.clock.jump_to is None and self.clock.mode in ("game", "speed") and goes_on(now, before):
                self.clock.go(before)
                now = before
        self._last_time = now
        order = self.clock.step(now, dt, self._hour_of_this_pc() if self.clock.mode == "real" else 0.0)
        jumped = self.world.follow(order, looked=True)
        if self.world.leapt_to is not None:
            self.natural = self.world.leapt_to    # a mission has set the clock: so it would stand without the mod, too
        if jumped:
            self._ground_at = 0.0                 # what was on its way is there now
            if self.world.leapt_to is None:       # our own leap: nobody has seen it yet. That of a mission is noticed a moment later
                self._ground_soon = self._last + 1.0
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
        return self.lottery.current if s.lottery_on.value else self.lull if s.stories_on.value else ""

    @property
    def seen(self) -> str:
        """The look of the weather where the host stands. Empty when it is none of ours."""
        look = self.ruling
        if self.mode == HOLD and not self.teller.telling and self.place[0] == WORLD:
            look = s.region_looks().get(self.climate, look)
        if look in LOOKS:
            return look
        layer = next((region.shown for region in self.world.regions() if region.key == self.place), "")             # a mood, or the game's own
        return look_of(layer) or next((name for name, own in self._fitting().items() if layer and own == layer), "")

    def _wanted(self, region: Region) -> Shown | None:
        climate = climate_of(region.sky, region.base)
        if self._under[1] and self.world.base == self._under[1] and region.sky == WORLD:
            climate = self._under[2]              # one sky for the whole world: the one that fits where the host stands
        look = self.ruling
        if self.mode == HOLD and not self.teller.telling and region.sky == WORLD:
            look = s.region_looks().get(climate, look)
        return resolve(look, region.sky, climate, bool(s.world_logic.value), self.file) if look else None

    def _weather(self) -> None:
        if self.played >= self.hold_until and self.mode == HOLD:
            self.let_go()
        self._stories()
        self._lottery()
        self._rest()
        look = LOOKS.get(self.ruling)
        base = look.base or self._for_friends(look) if look is not None and self.world.sky == WORLD else ""
        if base != self._under[1]:
            self._under = "", "", ""
        slowly = self.teller.fade if self.teller.telling else self._lull_fade if self.quiet else 0.0
        fade = max(slowly / self.story_pace, QUICKEST) if slowly else s.number(s.fade)
        melts = min(2.0 * fade, MELTS) if fade > RUSH and self._has_to_melt() else 0.0
        self.world.leans = not self.clock.goes_forward(self.world.time or 0.0, max(fade, melts))
        if base != self.world.base and self.world.sky == WORLD:
            # one new weather after another needs no neutral one in between: each states all of its colours itself. But the world logic makes a weather
            # of the game out of some
            new = [(shown := self._wanted(region)) is not None and shown.layer.startswith("WTU_") for region in self.world.regions()]
            if not all(new) and not self.keeper.clean(self.played, self.world.regions(), self.world, fade):
                return
            # another base sky, other lists of weather: give the old ones back first, or a combination stays in them for ever
            self.keeper.give_all_back(self.world.regions(), self.world, gone=False)
            self.world.set_base(base, fade)
        if self._hour_later is not None:          # now that the sky of the combination is there, its time of day comes
            if look is not None and look.hour == self._hour_later:
                self.clock.go(fraction_of(self._hour_later))
                # the clock leaps in a moment, and the sky with it. A weather that takes longer would be there at once when it leaps forward, but when it
                # leaps back only at the end of the game's timer, half a minute later and in one step
                fade, melts = WITH_THE_LEAP, 0.0
            self._hour_later = None
        if self.played >= self._again_at:
            self._again_at = math.inf             # a friend has arrived
            self.keeper.again(jumped=False)
            self.world.settle()
            self.world.push()
        self.keeper.step(self.played, [(region, self._wanted(region)) for region in self.world.regions()], fade, self.world, melts)
        self._veil(fade)

    # --- friends without the weather file ---------------------------------------------------------------------------------------------
    def _for_friends(self, look: Look) -> str:
        """The base sky that brings the closest weather of the game nearer to the new one. Chosen once for each weather, so that nothing changes
        while the host walks around. Nobody needs it while the host is alone and has the file; without it he is a friend like the others."""
        if not look.needs_file or not s.similar.value or self.file and not self._guests or self.mode == HOLD and not self.teller.telling and s.region_looks():
            return ""
        if self._under[0] != look.name:
            spot = self._spot
            shown = resolve(look.name, *spot)
            self._under = look.name, shown.under if shown is not None else "", spot.climate
        return self._under[1]

    def _veil(self, fade: float) -> None:
        """The colour of the new weather, faintly, over the picture of friends. One colour goes before the next one comes; once a minute it is said
        again, because the game has fades of its own that take ours away."""
        look = LOOKS.get(self.ruling)
        colour, strength = None, 0.0
        if s.veil.value and self._guests and look is not None and look.needs_file and self.file and not (self.no_sky_for_stories or self.world.scene):
            colour, strength = veil_of(look.name, is_night(self.world.time or 0.0))
        now, (old, was) = self.played, self._veiled
        if self._veil_next is not None:
            at, colour_next, strength_next = self._veil_next
            if now >= at:
                self._veil_next, self._veiled, self._veil_again = None, (colour_next, strength_next), now + VEIL_AGAIN
                if colour_next is not None:
                    self.world.veil(colour_next, 0.0, strength_next, fade / 2)
                else:
                    self.world.veil((0.0, 0.0, 0.0), 0.0, 0.0, 0.0, ends=True)
        elif colour != old:
            half = fade / 2 if old is not None else 0.0
            if old is not None:
                self.world.veil(old, was, 0.0, half)
            self._veil_next = now + half, colour, strength
        elif now >= self._veil_again and (colour is not None or now < self._veil_left):
            self._veil_again = now + VEIL_AGAIN
            if colour is not None:
                self.world.veil(colour, was, was, 0.1)
            else:
                self.world.veil((0.0, 0.0, 0.0), 0.0, 0.0, 0.0, ends=True)

    def _lift_the_veil(self) -> None:
        if self._veiled[0] is not None or self._veil_next is not None or self.played < self._veil_left:
            self._veiled, self._veil_next, self._veil_left = (None, 0.0), None, 0.0
            attempt("lift the veil", self.world.veil, (0.0, 0.0, 0.0), 0.0, 0.0, 0.0, True)

    def for_friends(self) -> str:
        """One line for the report: what somebody without the weather file sees where the host stands, and what is done for him."""
        region = next((region for region in self.world.regions() if region.key == self.place), None)
        shown = self._wanted(region) if region is not None else None
        colour, strength = self._veiled
        return (f"closest weather {shown.plain or '-' if shown is not None else '-'}, sky below it {self._under[1] or 'the own one'}"
                f" ({'on' if s.similar.value else 'off'}), veil {f'{strength:.2f}' if colour is not None else 'none'} ({'on' if s.veil.value else 'off'})")

    def _lottery(self) -> None:
        on = bool(s.lottery_on.value)
        if on and not self._lottery_was_on and self.mode == HOLD:
            self.let_go()                         # whoever switches the lottery on wants to see it
        if on and self.mode == FREE and not self.teller.telling:
            self.lottery.step(s.ticket_counts(), (s.number(s.lottery_from), s.number(s.lottery_to)), self.played, bool(s.lottery_order.value))
        if not on:
            self.lottery.current = ""
        self._lottery_was_on = on

    # --- stories ----------------------------------------------------------------------------------------------------------------------
    @property
    def story_pace(self) -> float:
        """How fast stories go by. On their own, unless the player lets them follow his clock; never so fast that nothing can arrive."""
        if not s.story_clock.value or s.freeze.value:
            return 1.0
        mode = s.clock_mode()
        speed = s.number(s.loop_speed) if mode == "loop" else s.number(s.night_speed if is_night(self.world.time or 0.0) else s.day_speed) if mode == "speed" else 1.0
        return min(4.0, max(0.25, speed))

    def _plan_story(self) -> None:
        self._planned_for = self._plan
        self._story_at = self.played + (60.0 * s.number(s.quiet) * self.rng.uniform(0.6, 1.45) if s.quiet_on.value else 0.0)

    @property
    def _plan(self) -> tuple[bool, bool, float]:
        """What the next story was planned with. Whoever switches stories on or changes the quiet time gets a new plan."""
        return bool(s.stories_on.value), bool(s.quiet_on.value), s.number(s.quiet)

    @property
    def climate(self) -> str:
        """Of the region the host stands in, whatever sky lies over it."""
        return climate_of(WORLD, self.world.home) if self.world.home and self.place[0] == WORLD else climate_of(*self.place)

    @property
    def due(self) -> float | None:
        """Where the clock stands, or will in a moment: during a cutscene a wish has to wait, and the next one builds on it."""
        return self.world.time if self.clock.jump_to is None else self.clock.jump_to

    @property
    def hour(self) -> float:
        now = self.due
        return hour_of(now) if now is not None else 12.0

    def _stories(self) -> None:
        self.teller.rests = bool(s.quiet_on.value)
        if self.teller.telling:
            self.teller.set_stay(s.number(s.stay), self.told)
            self.teller.step(self.told)
            if self.teller.telling:
                if self._out_of_place(self.teller.look):
                    self.teller.dress_anew(self.told)
                return
            self._plan_story()                    # without quiet stretches the next one begins in this very moment
        elif self._planned_for != self._plan:
            self._plan_story()
        if not s.stories_on.value or self.mode == HOLD or self.played < self._story_at:
            return
        story = None if self.no_sky_for_stories else self.teller.pick(s.told_stories(), self.hour, self.climate)
        if story is None:
            self._story_at = self.played + LOOK_AGAIN                        # none that is on fits now: soon after one does
        else:
            self.tell(story.name, asked=False)

    # --- never an everyday sky, as long as stories rule it
    @property
    def _spot(self) -> wonders.Place:
        return wonders.Place(self.place[0], self.climate, bool(s.world_logic.value), self.file)

    def _part(self) -> str:
        """The part of the day in which a weather that begins now will be seen: the sun may be about to go down, and some stories race it."""
        now, told, mode = self.due or 0.0, self.teller.time if self.teller.telling else None, s.clock_mode()
        here = wonders.NIGHT if is_night(now) else wonders.DAY
        if s.freeze.value or mode == "real":
            return here
        speed = s.number(s.loop_speed) if mode == "loop" else s.number(s.night_speed if is_night(now) else s.day_speed) if mode == "speed" else 1.0
        if told is not None and told.moves and mode != "loop":
            if told.goal is not None:
                return wonders.NIGHT if is_night(told.goal) else wonders.DAY
            speed = 0.0 if told.stop else told.speed
        way = speed * (40.0 + 36.0 * s.number(s.stay)) / self.world.day_length                   # until it has arrived and stayed for a while
        later = wonders.NIGHT if is_night(now + way) else wonders.DAY
        return wonders.BOTH if way > RACING or later != here and s.skip_part() != later else here

    def _finer(self, look: str, theme: str) -> str:
        """What the sky shows for a look of the book."""
        if self.no_sky_for_stories:
            return look
        return wonders.special(look, theme, self._spot, self._part(), self.hour, self.rng, bool(s.quiet_on.value), [look for look in (self.teller.look or self.lull, *self._shown_lately) if look])

    def _out_of_place(self, look: str) -> bool:
        """What was special when it began is an everyday sky now: the sun has gone down, or the host stands in another region."""
        if self.told < self._dress_at or self.world.soft or self.no_sky_for_stories or \
                self.teller.telling and self.teller.time is not None and self.teller.time.goal is not None:              # the sun is on its way there
            return False
        if not wonders.ordinary(look, self._spot, wonders.NIGHT if is_night(self.due or 0.0) else wonders.DAY):
            return False
        self._dress_at = self.told + DRESS_AGAIN
        return True

    @property
    def quiet(self) -> bool:
        """A quiet stretch between two stories rules the sky."""
        return bool(self.lull and s.stories_on.value and not self.teller.telling and self.mode == FREE and not s.lottery_on.value)

    def _rest(self) -> None:
        """Between two stories, or until one fits, gentle special skies follow each other slowly. The lottery goes before them."""
        if self.teller.telling or self.mode == HOLD or s.lottery_on.value or not s.stories_on.value or not (told := s.told_stories()) or self.no_sky_for_stories:
            self.lull, self._lull_until = "", 0.0
            return
        if self.told < self._lull_until and not (self.lull and self._out_of_place(self.lull)):
            return
        look = self._finer(wonders.QUIET, self.rng.choice(sorted({BOOK[name].theme for name in told})))
        self.lull, self._lull_fade = "" if look == wonders.QUIET else look, self.rng.uniform(30.0, 60.0)
        self._shown_lately = [look, *self._shown_lately][:5]                 # an evening shall not show the same three
        self._lull_until = self.told + (self._lull_fade + 120.0 * s.number(s.stay) * self.rng.uniform(0.85, 1.2) if self.lull else LOOK_AGAIN)

    @property
    def no_sky_for_stories(self) -> bool:
        """In a room, or under a sky without weather, nobody would see anything of a story."""
        return not tells(self.place[0], self.climate, bool(s.world_logic.value), self.file)

    def no_sky(self) -> str:
        """Why there is no weather here."""
        return self.t("here.hall" if self.climate == HALL and s.world_logic.value else "here.nothing")

    def any_story(self) -> Story | None:
        """One for somebody who asks: of those that are on, and if possible one that fits the place and the time."""
        names = s.told_stories() or set(BOOK)
        return self.teller.pick(names, self.hour, self.climate) or self.teller.pick(names, self.hour, self.climate, anywhere=True)

    @property
    def nothing_to_tell(self) -> bool:
        """Stories may begin by themselves, but none of those that are on fits the place and the time."""
        return bool(s.stories_on.value) and not self.teller.telling and (
            self.no_sky_for_stories or not self.teller.candidates(s.told_stories(), self.hour, self.climate))

    def tell(self, name: str | None, asked: bool = True, hands_off: bool = False) -> None:
        """``hands_off``: without the parts that move the clock. So does one that begins by itself while a part of the day is left out."""
        story = BOOK.get(name) if name else self.any_story()
        if story is None:
            self._plan_story()
            return
        self.teller.stay = s.number(s.stay)
        self.teller.begin(story, self.told)
        if hands_off or not asked and s.skip_part() != "none":
            self.teller.leave_the_clock()
        whisper = self.no_sky() if asked and self.no_sky_for_stories else self.t(f"story.{story.name}.say")
        self.say(f"{self.title(story.name)}: {whisper}" if asked else whisper, story=not asked)

    def drop_story(self) -> None:
        self.teller.stop()
        self._plan_story()

    def end_story(self) -> None:
        if self.teller.telling:
            self.drop_story()
            self.say(self.t("say.story_off"))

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
            if self.mode != HOLD or self.look and LOOKS[self.look].base:              # a combination is one sky for all regions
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
        # Not at once: a jump makes the game draw a weather of its own, and the neutral one that takes the colours of the last out of the world would have
        # to wait behind that for half a minute
        self._hour_later = hour if self.world.sky == WORLD and self.clock.mode != "real" else None
        self._explain(look, climate)

    def _explain(self, look: str, climate: str) -> None:
        sky, here = (WORLD, climate) if climate else (self.place[0], self.climate)
        shown = resolve(look, sky, here, bool(s.world_logic.value), self.file)
        if shown is None:
            self.say(self.t("here.hall" if here == HALL and s.world_logic.value else "say.nothing"))
        elif LOOKS[look].needs_file and not self.file:
            self.say(self.t("say.no_file", self.name(look), self.layer_name(shown.layer)))
        elif shown.look != look:
            self.say(self.t("say.instead", self.name(look), self.shown_name(shown)))
        else:
            self.say(self.t("say.weather", self.name(look)))

    def layer_name(self, layer: str) -> str:
        """The player's word for a layer of the game."""
        return self.name(look) if (look := look_of(layer)) else layer or self.t("own_weather")

    def let_go(self) -> None:
        """The weather the player has chosen goes, everything else stays."""
        self.mode, self.look, self.hold_until = FREE, "", math.inf
        if s.region_looks():
            s.regions.value = {}
        if not self.save():
            s.state.save()

    def free(self) -> None:
        """The game decides again."""
        self.drop_story()
        s.lottery_on.value = False
        self.let_go()
        self.say(self.t("say.free"))

    def reset(self) -> None:
        """Weather and time as if the mod was not there. What the player collected, favourites and tickets, stays."""
        self.drop_story()
        self.clock.jump_to = self._hour_later = None                         # a time that still waits for the end of a scene
        s.lottery_on.value, s.stories_on.value, s.freeze.value = False, False, False
        s.clock.value, s.skip.value = s.clock.default_value, s.skip.default_value
        if not self._loaded:                      # from the menu, before any world was there: nothing of it is remembered then
            s.state.value = {"held": False}
        self.let_go()
        self.say(self.t("say.reset"))

    def keep_for(self, minutes: float) -> None:
        """How long a chosen weather stays; counts for the one that is there now, too."""
        s.put(s.minutes, minutes)
        if self.mode == HOLD:
            self.hold_until = self.played + 60.0 * minutes if minutes else math.inf

    def _fitting(self) -> dict[str, str]:
        """Every weather that can be had here as it is, and its layer."""
        climate, sky, logic = self.climate, self.place[0], bool(s.world_logic.value)
        return {name: shown.layer for name, look in LOOKS.items() if not (look.needs_file and not self.file)
                and (shown := resolve(name, sky, climate, logic, self.file)) is not None and shown.look == name}

    def any_fitting(self) -> str:
        """For "Surprise me": no everyday weather, and none that is hardly to be seen at this time of day."""
        fitting = [name for name in self._fitting() if name != self.seen]
        when = wonders.NIGHT if is_night(self.due or 0.0) else wonders.DAY
        special = [name for name in fitting if LOOKS[name].hour is not None or not wonders.ordinary(name, self._spot, when)]
        return self.rng.choice(special or fitting) if fitting else ""

    def next_look(self, way: int) -> str:
        names = list(self._fitting())
        if not names:
            return ""
        place = names.index(self.look) if self.look in names else -1 if way > 0 else 0
        return names[(place + way) % len(names)]

    def draw(self) -> None:
        self.drop_story()
        s.lottery_on.value = self._lottery_was_on = True
        self.let_go()
        if name := self.lottery.draw(s.ticket_counts(), (s.number(s.lottery_from), s.number(s.lottery_to)), self.played,
                                     bool(s.lottery_order.value)):
            self.say(self.t("say.lottery", self.name(name)))

    # --- the clock
    def stands_at(self) -> str:
        now = self.clock.frozen_at if self.clock.frozen_at is not None else self.world.time
        return clock_text(now if now is not None else 0.0)

    def _hour_stays(self) -> None:
        """The player has just said something about the clock, while a combination still waits for its neutral weather, and its time of day with it. That time only
        counts if the clock would stay there."""
        if self._hour_later is not None and self.rules.leaves(self._hour_later):
            self._hour_later = None

    def freeze(self, on: bool) -> None:
        now = self.due
        if now is None or on == bool(s.freeze.value):
            return
        s.freeze.value = on
        if on:
            self.clock.freeze(now)                # the time of a combination that is still to come goes on counting: there it will stand
            self.say(self.t("say.frozen", clock_text(fraction_of(self._hour_later) if self._hour_later is not None else now)))
        else:
            self.clock.mode = s.clock_mode()
            self.say(self.t("say.running"))
        self.save()

    def toggle_freeze(self) -> None:
        self.freeze(not s.freeze.value)

    def set_clock(self, mode: str) -> None:
        s.put(s.clock, next(text for text, word in s.CLOCKS.items() if word == mode))
        if self.clock.mode != "freeze":
            self.clock.mode = mode                # at once: the next wish may ask for an hour
        self._hour_stays()

    def set_loop(self, start: float, end: float, speed: float) -> None:
        s.loop_from.value, s.loop_to.value, s.loop_speed.value = start, end, speed                   # first, set_clock looks at them
        self.set_clock("loop")
        s.state.save()

    def set_skip(self, part: str) -> None:
        s.put(s.skip, next(text for text, word in s.SKIPS.items() if word == part))
        self.clock.skip, self.clock.at_once = part, True
        self._hour_stays()

    def set_hour(self, hour: float) -> None:
        self._hour_later = None
        self.clock.go(fraction_of(hour))
        self.say(self.t("say.time", clock_text(fraction_of(hour))))

    def drag(self, hour: float | None) -> None:
        """The player pulls the sun along the time bar; None: he let go."""
        self._hour_later = None
        if hour is None and self.clock.drag is not None and self.world.stands_still:
            self.clock.go(self.clock.drag)        # nothing has moved yet: it counts as soon as the clock goes on
        self.clock.drag = fraction_of(min(hour, 23.99)) if hour is not None else None

    def scrub(self, way: int) -> None:
        """Rewind (-1), forward (1), or let go of it (0) with a key of the player's own: nobody is asked then, only told."""
        ended, self.clock.scrub = self.clock.scrub and not way, way
        if ended:
            self.wishes.append(lambda: self.wish(question) if (question := self.rules.let_go_of_time()) is not None else None)

    def other_half(self) -> float:
        """Day, when it is night, and the other way round."""
        return 22.0 if 6.0 <= self.hour < 20.0 else 8.0

    # --- for the window -----------------------------------------------------------------------------------------------------------------
    def status(self) -> str:
        t = self.t
        if not self.ready:
            return t("not_here") if self.world.host else t("not_host")
        if self.teller.story is not None:
            text = f"{t('now.story', self.title(self.teller.story.name))} - {self.name(self.teller.look)}"
        elif self.mode == HOLD:
            text = self.chosen_names() + (", " + t("left", self.minutes_left()) if self.hold_until < math.inf else "")
        elif s.lottery_on.value and self.lottery.current:
            text = f"{t('now.lottery', self.name(self.lottery.current))}, {t('left', self.lottery_left())}"
        elif self.quiet:
            text = t("now.quiet", self.name(self.lull))
        else:
            text = t("game_weather")
        guests = f"   |   {t('guests', self._guests)}" if self._guests else ""
        return f"{t('now')}: {text}{guests}"

    def at_once(self) -> None:
        """After a click: the world is looked at in the next turn, not in the next second."""
        self._slow_at, self._decided = 0.0, True

    def minutes_left(self) -> int:
        """Until a chosen weather is over; 0: it stays."""
        return math.ceil((self.hold_until - self.played) / 60.0) if self.mode == HOLD and self.hold_until < math.inf else 0

    def lottery_left(self) -> int:
        return max(0, math.ceil((self.lottery.until - self.played) / 60.0))

    def who_weather(self) -> list[tuple[str, str]]:
        """Who can decide about the weather, the strongest first, and what he is doing. The first that is not idle decides."""
        t, story, held = self.t, self.teller.story, self.mode == HOLD
        stories = self.title(story.name) if story is not None else t("who.off") if not s.stories_on.value else t("who.waits") if held \
            else t("who.no_fit") if self.nothing_to_tell else t("now.quiet", self.name(self.lull)) if self.quiet else t("who.pause")
        choice = t("who.none")
        if held:
            choice = self.chosen_names() + (", " + t("left", self.minutes_left()) if self.hold_until < math.inf else "")
        drawn = t("who.off")
        if s.lottery_on.value:
            drawn = t("who.waits") if story is not None or held or not self.lottery.current else \
                f"{self.name(self.lottery.current)}, {t('left', self.lottery_left())}"
        return [("who.story", stories), ("who.choice", choice), ("who.lottery", drawn), ("who.game", t("who.always"))]

    def deciding(self) -> int:
        """The place in ``who_weather`` of the one who decides now."""
        return 0 if self.teller.telling or self.quiet else 1 if self.mode == HOLD else 2 if s.lottery_on.value and self.lottery.current else 3

    def who_time(self) -> list[tuple[str, str]]:
        """The same for the clock. A real clock and a loop leave a story no room, any other clock does."""
        t, mode, story = self.t, s.clock_mode(), self.teller.story
        clock = t("clock." + mode) + (f", {t('skip')}: {t('skip.' + s.skip_part())}" if s.skip_part() != "none" else "")
        told = self.title(story.name) if story is not None and self.teller.moves_time else t("who.off")
        rows = [("who.story", told), ("who.clock", clock)]
        return [("who.freeze", self.stands_at() if s.freeze.value else t("who.off")), *(reversed(rows) if mode in ("real", "loop") else rows)]

    def deciding_time(self) -> int:
        told = self.teller.time if self.teller.telling else None
        return 0 if s.freeze.value else 1 if s.clock_mode() in ("real", "loop") or told is not None and told.moves else 2
