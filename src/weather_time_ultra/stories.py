"""Tells weather stories. A story is a small map of beats with weighted ways between them, not a fixed list.

What keeps two runs of the same story apart:
- a temperament drawn at the start: pace (how long everything takes) and boldness (whether it dares the "!" or prefers the "~" ways);
- branches, among them ways that end early: some storms simply pass by;
- breathing: inside a beat the strength of rain, snow or dust rises and falls now and then, other moods drift to a related one;
- relatives: now and then a beat shows a related mood instead of the one in the book (fog that is ash, a storm that is only lightning);
- interludes: between two beats the sky sometimes takes a detour in the colours of the story's theme;
- encores: when all seems over, an earlier beat may return once.

Knows neither the game nor the settings. Time is play time in seconds, given from outside.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .daytime import StoryTime, fraction_of

THEMES = ("nature", "dread", "cosmic", "madness")
_BREATHING = ("fall1", "fall2", "fall3")
RELATIVE, DRIFT, INTERLUDE, ENCORE = 0.22, 0.45, 0.18, 0.2          # chances
GLIDE = 8.0                                       # seconds in which the sun goes to another time instead of jumping there
LONGEST = 35 * 60.0                               # after this many seconds a story does not go round once more
END = "-"


@dataclass(frozen=True)
class Beat:
    looks: str                                    # "fall1:3 !fall3 ~calm:2": weights, "!" for the bold, "~" for the timid
    minutes: tuple[float, float]
    next: str = END                               # the same form, names of beats or "-" for the end
    fade: tuple[float, float] = (20.0, 60.0)      # seconds the weather takes to change
    time: str = ""                                # "slow 0.4", "fast 6", "stop", "to 23.5 40" (hour, seconds), "jump 0" (a quick glide)
    breathes: bool = False


@dataclass(frozen=True)
class Story:
    name: str
    theme: str
    weight: float
    beats: dict[str, Beat]
    hours: tuple[float, float] | None = None      # it only begins in this part of the day
    climates: frozenset[str] = frozenset()        # empty = everywhere

    @property
    def first(self) -> str:
        return next(iter(self.beats))

    @property
    def moves_time(self) -> bool:
        """Whether it does something with the clock. While the player holds the time these parts are left out."""
        return any(beat.time for beat in self.beats.values())


def story_of(theme: str) -> Callable[..., Story]:
    def build(name: str, weight: float, beats: dict[str, Beat], hours: tuple[float, float] | None = None, climates: str = "") -> Story:
        return Story(name, theme, weight, beats, hours, frozenset(climates.split()))
    return build


def parse(ways: str) -> list[tuple[str, float, int]]:
    """"a:3 !b" -> [("a", 3.0, 0), ("b", 1.0, 1)]"""
    found = []
    for part in ways.split():
        nature = {"!": 1, "~": -1}.get(part[0], 0)
        name, _, weight = part.lstrip("!~").partition(":")
        found.append((name, float(weight) if weight else 1.0, nature))
    return found


def time_of(text: str) -> StoryTime | None:
    if not text:
        return None
    word, *numbers = text.split()
    values = [float(number) for number in numbers]
    if word in ("slow", "fast"):
        return StoryTime(speed=values[0])
    if word == "stop":
        return StoryTime(stop=True)
    if word == "to":
        return StoryTime(goal=fraction_of(values[0]), seconds=values[1])
    if word == "jump":
        return StoryTime(goal=fraction_of(values[0]), seconds=GLIDE)
    raise ValueError(text)


def in_hours(hour: float, window: tuple[float, float] | None) -> bool:
    if window is None:
        return True
    start, end = window
    return start <= hour < end if start <= end else hour >= start or hour < end


@dataclass
class Teller:
    stories: dict[str, Story]
    rng: random.Random = field(default_factory=random.Random)
    relatives: dict[str, tuple[str, ...]] = field(default_factory=dict)      # look -> looks that can stand in for it
    palettes: dict[str, str] = field(default_factory=dict)                   # theme -> looks for interludes, with weights
    story: Story | None = None
    beat: str = ""
    look: str = ""
    fade: float = 30.0
    time: StoryTime | None = None
    pace: float = 1.0
    bold: float = 0.0
    recent: list[str] = field(default_factory=list)
    _until: float = 0.0
    _since: float = 0.0
    _breath_at: float = math.inf
    _calm_look: str = ""
    _after: str = ""                              # interlude: the beat that follows it
    _told: list[str] = field(default_factory=list)
    _encore: bool = False
    hands_off: bool = False                       # the player has set the clock himself: this story no longer moves it

    @property
    def telling(self) -> bool:
        return self.story is not None

    # --- choosing ------------------------------------------------------------------------------------------------------------------
    def _draw(self, ways: str) -> str:
        options = parse(ways)
        weights = [weight * math.exp(0.6 * self.bold * nature) for _name, weight, nature in options]
        return self.rng.choices([name for name, *_rest in options], weights)[0]

    def candidates(self, themes: set[str], hour: float, climate: str) -> list[tuple[Story, float]]:
        found = []
        for story in self.stories.values():
            if story.theme not in themes or not in_hours(hour, story.hours) or (story.climates and climate not in story.climates):
                continue
            weight = story.weight
            if story.name in self.recent[-1:]:
                continue
            if story.name in self.recent[-8:]:
                weight *= 0.15                    # what was told lately stays quiet for a while
            found.append((story, weight))
        return found

    def pick(self, themes: set[str], hour: float, climate: str) -> Story | None:
        found = self.candidates(themes, hour, climate)
        return self.rng.choices([story for story, _w in found], [weight for _s, weight in found])[0] if found else None

    # --- telling -------------------------------------------------------------------------------------------------------------------
    def begin(self, story: Story, now: float) -> None:
        self.story = story
        self.pace = min(1.8, max(0.55, math.exp(self.rng.gauss(0.0, 0.28))))
        self.bold = min(2.0, max(-2.0, self.rng.gauss(0.0, 1.0)))
        self.recent = [*self.recent, story.name][-12:]
        self._since, self._told, self._encore, self.hands_off = now, [], False, False
        self._enter(story.first, now)

    def leave_the_clock(self) -> None:
        """The story goes on, but without its parts that move the sun."""
        self.hands_off, self.time = True, None

    @property
    def moves_time(self) -> bool:
        return self.story is not None and self.story.moves_time and not self.hands_off

    def stop(self) -> None:
        self.story, self.beat, self.look, self.time, self._breath_at, self._after = None, "", "", None, math.inf, ""

    def _enter(self, name: str, now: float) -> None:
        assert self.story is not None
        beat = self.story.beats[name]
        self.beat, self._after = name, ""
        self._told.append(name)
        look = self._draw(beat.looks)
        if self.rng.random() < RELATIVE:
            look = self._relative(look)
        self.look = self._calm_look = look
        self.fade = self.rng.uniform(*beat.fade)
        self.time = None if self.hands_off else time_of(beat.time)
        low, high = beat.minutes
        self._until = now + 60.0 * self.rng.triangular(low, high) * self.pace
        self._breath_at = now + (self.rng.uniform(40.0, 120.0) if beat.breathes else self.rng.uniform(75.0, 240.0))

    def _relative(self, look: str) -> str:
        family = self.relatives.get(look)
        return self.rng.choice(family) if family else look

    def _go_on(self, name: str, now: float) -> None:
        """To the next beat, sometimes with a detour, or to the end, sometimes with an encore."""
        assert self.story is not None
        if now - self._since > LONGEST:
            name = END
        elif name == END and not self._encore and len(self._told) > 1 and self.rng.random() < ENCORE:
            self._encore = True
            name = self.rng.choice(self._told[1:])
        if name == END:
            self.stop()
        elif not self._after and (palette := self.palettes.get(self.story.theme)) and self.rng.random() < INTERLUDE:
            self.look = self._calm_look = self._draw(palette)
            self.fade, self.time = self.rng.uniform(12.0, 35.0), None
            self._until, self._breath_at, self._after = now + self.rng.uniform(35.0, 100.0) * self.pace, math.inf, name
        else:
            self._enter(name, now)

    def left(self, now: float) -> float:
        return max(0.0, self._until - now)

    def step(self, now: float) -> bool:
        """Moves on when it is time. True when the sky or the clock has something new to do."""
        if self.story is None:
            return False
        if now >= self._until:
            self._go_on(self._after or self._draw(self.story.beats[self.beat].next), now)
            return True
        if now >= self._breath_at:
            self._breath_at = now + self.rng.uniform(35.0, 110.0)
            return self._breathe()
        return False

    def _breathe(self) -> bool:
        """The rain gets a little stronger, or weaker, the fog turns to haze, and it finds back."""
        if self.rng.random() > DRIFT:
            return False
        if self.look != self._calm_look:
            self.look = self._calm_look
        elif self._calm_look not in _BREATHING:
            self.look = self._relative(self._calm_look)
            if self.look == self._calm_look:
                return False
        else:
            place = _BREATHING.index(self.look) + self.rng.choice((-1, 1))
            if not 0 <= place < len(_BREATHING):
                return False
            self.look = _BREATHING[place]
        self.fade = self.rng.uniform(15.0, 40.0)
        return True

    # --- between two sessions ------------------------------------------------------------------------------------------------------
    def save(self, now: float) -> dict[str, Any]:
        data: dict[str, Any] = {"recent": list(self.recent)}
        if self.story is not None:
            data |= {"clock": self.time is not None, "story": self.story.name, "beat": self.beat, "look": self.look, "left": round(self.left(now), 1),
                     "pace": round(self.pace, 3), "bold": round(self.bold, 3), "hands_off": self.hands_off}
        return data

    def load(self, data: Any, now: float) -> None:
        """Takes what fits; a file edited by hand or from another version never stops the mod."""
        self.stop()
        if not isinstance(data, dict):
            return
        recent = data.get("recent")
        self.recent = [name for name in recent if isinstance(name, str) and name in self.stories][-12:] if isinstance(recent, list) else []
        name, beat = data.get("story"), data.get("beat")
        story = self.stories.get(name) if isinstance(name, str) else None
        if story is None or not isinstance(beat, str) or beat not in story.beats:
            return
        self.story, self._since, self._told, self._encore = story, now, [], True
        self.hands_off = data.get("hands_off") is True
        self.pace, self.bold = _number(data.get("pace"), 0.55, 1.8, 1.0), _number(data.get("bold"), -2.0, 2.0, 0.0)
        self._enter(beat, now)
        look = data.get("look")
        if isinstance(look, str) and look in self._possible(story, self.beat):
            self.look = look
        if self.time is not None and (self.time.goal is not None or data.get("clock") is False):
            self.time = None                      # a jump is not made twice; a clock that stands or crawls goes on doing so
        self._until = now + _number(data.get("left"), 5.0, 7200.0, 60.0)

    def _possible(self, story: Story, beat: str) -> set[str]:
        own = {name for name, *_rest in parse(story.beats[beat].looks)}
        palette = {name for name, *_rest in parse(self.palettes.get(story.theme, ""))}
        return own | palette | set(_BREATHING) | {name for look in own for name in self.relatives.get(look, ())}


def finite(value: Any) -> float | None:
    """The number, or None. The settings file can be edited by hand: there may be a word, nan, or a whole number with 400 digits."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return float(value) if math.isfinite(value) else None
    except OverflowError:
        return None


def _number(value: Any, low: float, high: float, default: float) -> float:
    found = finite(value)
    return default if found is None else min(high, max(low, found))
