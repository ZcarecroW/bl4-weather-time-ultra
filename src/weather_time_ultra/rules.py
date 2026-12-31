"""What excludes what. Every wish of the player goes through here first: ``Rules.weather(...)`` and the others change nothing, they say
what else would have to give way. The window shows that and asks; only then ``Question.answer`` does it.

A setting that merely has to wait and goes on by itself later is no reason to ask. ``waits`` names those, each with a way out.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from . import presets
from . import settings as s
from .catalog import LOOKS, WORLD, resolve
from .daytime import fraction_of, hour_text, in_loop, is_night
from .stories import THEMES
from .story_book import BOOK

if TYPE_CHECKING:
    from .director import Director

HOLD = "hold"
Act = Callable[[], None]


def _nothing() -> None:
    """The wish itself does it, for example when a new weather takes the place of the old one."""


@dataclass(frozen=True)
class Change:
    text: str
    do: Act = _nothing


@dataclass
class Question:
    title: str
    act: Act                                      # what was asked for
    changes: list[Change] = field(default_factory=list)
    other: tuple[str, Act] | None = None          # a third way: the words of its button, and what it does

    def answer(self) -> None:
        for change in self.changes:
            change.do()
        self.act()


class Rules:
    def __init__(self, director: Director) -> None:
        self.d = director

    # --- the single things that can give way -----------------------------------------------------------------------------------------
    def _story_ends(self) -> list[Change]:
        story = self.d.teller.story
        return [Change(self.d.t("change.story_ends", self.d.title(story.name)), self.d.drop_story)] if story is not None else []

    def _weather_goes(self, key: str = "change.weather_goes") -> list[Change]:
        return [Change(self.d.t(key, self.d.chosen_names()), self.d.let_go)] if self.d.mode == HOLD else []

    def _regions_go(self) -> list[Change]:
        own = s.region_looks()
        return [Change(self.d.t("change.regions_go", ", ".join(self.d.region_name(climate) for climate in own)))] if own else []

    def _lottery_goes(self, key: str = "change.lottery_goes") -> list[Change]:
        return [Change(self.d.t(key), lambda: s.put(s.lottery_on, False))] if s.lottery_on.value else []

    def _stories_go(self) -> list[Change]:
        """While they are on, the sky is never the game's own."""
        return [Change(self.d.t("change.stories_off"), lambda: s.put(s.stories_on, False))] if s.stories_on.value else []

    def _lottery_without_room(self, stories: bool, quiet: bool) -> list[Change]:
        """Story follows story: a lottery would never draw again."""
        return self._lottery_goes("change.lottery_no_gap") if stories and not quiet else []

    def _room_for_the_lottery(self) -> list[Change]:
        if s.quiet_on.value or not s.stories_on.value:
            return []
        return [Change(self.d.t("change.quiet_on"), lambda: s.put(s.quiet_on, True))]

    def _unfreeze(self) -> list[Change]:
        return [Change(self.d.t("change.unfreeze", self.d.stands_at()), lambda: self.d.freeze(False))] if s.freeze.value else []

    def _clock_game(self) -> list[Change]:
        return [Change(self.d.t("change.clock_game", self.d.t("clock." + s.clock_mode())), lambda: self.d.set_clock("game"))]

    def _skip_off(self) -> list[Change]:
        skip = s.skip_part()
        return [Change(self.d.t("change.skip_off", self.d.t("skip." + skip)), lambda: self.d.set_skip("none"))] if skip != "none" else []

    def _story_lets_the_clock(self) -> list[Change]:
        """A story would pull the clock away again."""
        story = self.d.teller.story
        if story is None or not self.d.teller.moves_time:
            return []
        return [Change(self.d.t("change.story_clock", self.d.title(story.name)), self.d.teller.leave_the_clock)]

    def _hour(self, hour: float) -> list[Change]:
        """A clock that would leave this hour again at once. Frozen time goes before every clock and stays where it is put."""
        if s.freeze.value:
            return []
        mode, changes = s.clock_mode(), []
        if mode == "real" or mode == "loop" and not in_loop(hour, s.number(s.loop_from), s.number(s.loop_to)):
            changes += self._clock_game()
        if s.skip_part() == ("night" if is_night(fraction_of(hour)) else "day"):
            changes += self._skip_off()
        return changes

    def leaves(self, hour: float) -> bool:
        """Whether the clock, as it is set now, would not stay at this hour."""
        return bool(self._hour(hour))

    def _tickets_there(self) -> list[Change]:
        if any(s.ticket_counts().values()):
            return []
        return [Change(self.d.t("change.tickets", self.d.t("mix.everyday")), lambda: s.put(s.tickets, dict(presets.MIXES["everyday"])))]

    # --- the wishes ------------------------------------------------------------------------------------------------------------------
    def weather(self, look: str, climate: str = "") -> Question:
        d, info = self.d, LOOKS[look]
        changes, other = self._story_ends(), None
        if info.base and climate:
            changes.append(Change(d.t("change.everywhere", d.region_name(climate))))
            climate = ""
        if not climate:
            changes += self._regions_go()
        elif d.mode == HOLD and d.look and LOOKS[d.look].base:                    # under its sky there is only one region
            changes.append(Change(d.t("change.weather_goes", d.name(d.look))))
        if not s.number(s.minutes):
            changes += self._lottery_goes("change.lottery_off")
        if info.hour is not None and d.world.sky == WORLD:
            changes += self._hour(info.hour)
            if s.freeze.value and abs(d.hour - info.hour) > 0.1:
                changes.append(Change(d.t("change.frozen_moves", d.stands_at(), hour_text(info.hour))))
        if s.world_logic.value:
            sky, here = (WORLD, climate) if climate else (d.place[0], d.climate)
            shown, free = resolve(look, sky, here, True, d.file), resolve(look, sky, here, False, d.file)
            if free is not None and free.look == look and (shown is None or shown.look != look) and not (info.needs_file and not d.file):
                becomes, kept = d.shown_name(shown), list(changes)
                changes.append(Change(d.t("change.logic_off", d.name(look), becomes), lambda: s.put(s.world_logic, False)))
                other = (d.t("other.logic", becomes), Question("", lambda: d.choose(look, climate), kept).answer)
        return Question(d.name(look), lambda: d.choose(look, climate), changes, other)

    def surprise(self) -> Question | None:
        look = self.d.any_fitting()
        return self.weather(look) if look else None

    def free(self) -> Question:
        question = Question(self.d.t("free"), self.d.free, [*self._story_ends(), *self._lottery_goes(), *self._regions_go(), *self._stories_go()])
        if s.stories_on.value and self.d.mode == HOLD:
            question.other = self.d.t("other.stories_stay"), self.d.let_go
        return question

    def logic(self, on: bool) -> Question:
        d, changes = self.d, []
        held = [(d.look, d.place[0], d.climate), *((look, WORLD, climate) for climate, look in s.region_looks().items())]
        for look, sky, climate in held if on and d.mode == HOLD else ():
            shown, free = (resolve(look, sky, climate, logic, d.file) if look else None for logic in (True, False))
            if (shown.look != look if shown is not None else free is not None) and LOOKS[look].needs_file <= d.file:
                changes.append(Change(d.t("change.logic_look", d.name(look), d.shown_name(shown))))
        return Question(d.t("logic"), lambda: s.put(s.world_logic, on), changes)

    def time(self, hour: float) -> Question:
        return Question(hour_text(hour), lambda: self.d.set_hour(hour), [*self._hour(hour), *([] if s.freeze.value else self._story_lets_the_clock())])

    def let_go_of_time(self) -> Question | None:
        """Rewind or forward has just ended, and the clock is where the player wants it. None when it stays there by itself."""
        question = self.time(self.d.hour)
        question.act = _nothing
        return question if question.changes else None

    def clock(self, mode: str) -> Question:
        changes = [*self._unfreeze(), *(self._skip_off() if mode in ("real", "loop") else self._story_lets_the_clock())]
        return Question(self.d.t("clock." + mode), lambda: self.d.set_clock(mode), changes)

    def loop(self, name: str) -> Question:
        question = self.clock("loop")
        question.title, question.act = self.d.t("loop." + name), lambda: self.d.set_loop(*presets.LOOPS[name])
        return question

    def skip(self, part: str) -> Question:
        changes = []
        if part != "none":
            changes = [*self._unfreeze(), *(self._clock_game() if s.clock_mode() in ("real", "loop") else []), *self._story_lets_the_clock()]
        return Question(f"{self.d.t('skip')}: {self.d.t('skip.' + part)}", lambda: self.d.set_skip(part), changes)

    def story(self, name: str | None = None) -> Question | None:
        d = self.d
        story = BOOK[name] if name else d.any_story()
        if story is None:
            return None
        changes, other = self._story_ends(), None
        way = self._unfreeze() if s.freeze.value else self._clock_game() if s.clock_mode() in ("real", "loop") else []
        if story.moves_time and (way := [*way, *self._skip_off()]):
            changes += way
            other = (d.t("other.story" if s.freeze.value else "other.clock"), lambda: d.tell(story.name, hands_off=True))
        return Question(d.title(story.name), lambda: d.tell(story.name), changes, other)

    def stories(self, on: bool) -> Question:
        changes = []
        if on:
            changes += self._weather_goes("change.weather_goes_story") if self.d.hold_until == math.inf else []
            kinds = s.told_themes()
            if not kinds:
                changes.append(Change(self.d.t("change.themes_on"), lambda: [s.put(option, True) for option in s.themes.values()] and None))
            changes += self._singles_there(kinds or set(THEMES))
            changes += self._lottery_without_room(True, bool(s.quiet_on.value))
        return Question(self.d.t("tab.stories"), lambda: s.put(s.stories_on, on), changes)

    def quiet(self, on: bool) -> Question:
        return Question(self.d.t("stories.rest"), lambda: s.put(s.quiet_on, on), self._lottery_without_room(bool(s.stories_on.value), on))

    def _singles_there(self, kinds: set[str]) -> list[Change]:
        """Kinds that are on, or will be in a moment, but every single story of them is off: nothing would begin."""
        names, off = {name for name, story in BOOK.items() if story.theme in kinds}, s.silent()
        if names - off:
            return []
        return [Change(self.d.t("change.singles_on", ", ".join(self.d.t("theme." + theme) for theme in THEMES if theme in kinds)), lambda: s.silence(off - names))]

    def theme(self, theme: str, on: bool) -> Question:
        return Question(self.d.t("theme." + theme), lambda: s.put(s.themes[theme], on), self._singles_there({theme}) if on else [])

    def single(self, name: str, on: bool) -> Question:
        """Whether this story may begin by itself. In a kind that is off that means: the kind as well."""
        d, off, theme = self.d, s.silent(), BOOK[name].theme
        family = {other for other, story in BOOK.items() if story.theme == theme}
        question = Question(d.title(name), lambda: s.silence(off - {name} if on else off | {name}))
        if on and theme not in s.told_themes():
            kind = Change(d.t("change.kind_on", d.t("theme." + theme), len(family - off | {name})), lambda: s.put(s.themes[theme], True))
            question.changes.append(kind)
            if family - off - {name}:
                question.other = d.t("other.only_this"), lambda: (kind.do(), s.silence((off | family) - {name})) and None
        return question

    def singles(self, theme: str, on: bool) -> Question:
        """All stories of one kind, or none of them: from there it is quicker to pick a few."""
        family = {name for name, story in BOOK.items() if story.theme == theme}

        def act() -> None:
            s.silence(s.silent() - family if on else s.silent() | family)
            if on:
                s.put(s.themes[theme], True)
        return Question(self.d.t("theme." + theme), act)

    def every_story(self) -> None:
        for option in s.themes.values():
            s.put(option, True)
        s.silence(())

    def lottery(self, on: bool) -> Question:
        changes = [*self._weather_goes(), *self._tickets_there(), *self._room_for_the_lottery()] if on else []
        return Question(self.d.t("lottery.on"), lambda: s.put(s.lottery_on, on), changes)

    def draw(self) -> Question:
        return Question(self.d.t("lottery.draw"), self.d.draw, [*self._story_ends(), *self._weather_goes(), *self._tickets_there(), *self._room_for_the_lottery()])

    def tickets(self, new: dict[str, int], title: str = "") -> Question:
        changes = self._lottery_goes() if not any(new.values()) else []
        return Question(title or self.d.t("tab.lottery"), lambda: s.put(s.tickets, new), changes)

    def mix(self, name: str) -> Question:
        question, now = self.tickets(dict(presets.MIXES[name]), self.d.t("mix." + name)), s.ticket_counts()
        if any(now.values()) and not presets.mix_of(now):
            question.changes.insert(0, Change(self.d.t("change.own_tickets")))
        return question

    # --- what waits ------------------------------------------------------------------------------------------------------------------
    def waits(self, tab: str) -> list[tuple[str, str, Callable[[], Question | None] | None]]:
        """Things on this page that are switched on and yet do nothing now: why, and the button that ends it, sometimes with a question.
        No button: only going somewhere else helps."""
        d, found = self.d, []
        if tab == "stories":
            if s.stories_on.value and d.mode == HOLD and not d.teller.telling:
                text = d.t("wait.weather", d.chosen_names()) if d.hold_until == math.inf else d.t("wait.weather_timed", d.chosen_names(), d.minutes_left())
                found.append((text, d.t("wait.let_go"), d.let_go))
            if s.freeze.value and (s.stories_on.value or d.teller.telling):
                found.append((d.t("wait.frozen_story"), d.t("wait.run"), lambda: d.freeze(False)))
            if s.stories_on.value and not s.told_stories():
                found.append((d.t("wait.none_on"), d.t("stories.all"), self.every_story))
            elif d.no_sky_for_stories and not d.teller.telling:
                found.append((d.t("wait.no_sky", d.no_sky()), "", None))
            elif d.nothing_to_tell and d.mode != HOLD:
                found.append((d.t("wait.no_fit"), d.t("stories.now"), self.story))
        elif tab == "lottery" and s.lottery_on.value:
            if d.teller.story is not None:
                found.append((d.t("wait.story", d.title(d.teller.story.name)), d.t("wait.end"), d.drop_story))
            if d.mode == HOLD:
                found.append((d.t("wait.lottery", d.chosen_names()), d.t("wait.let_go"), d.let_go))
        elif tab == "time" and s.freeze.value and (s.clock_mode() != "game" or s.skip_part() != "none"):
            found.append((d.t("wait.frozen"), d.t("wait.run"), lambda: d.freeze(False)))
        return found


assert set(THEMES) == set(s.themes)
