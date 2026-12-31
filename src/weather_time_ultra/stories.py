"""Tells weather stories. A story is a small map of beats with weighted ways between them, not a fixed list.

What keeps two runs of the same story apart:
- a temperament drawn at the start: pace (how long everything takes) and boldness (whether it dares the "!" or prefers the "~" ways);
- branches, among them ways that end early: some storms simply pass by;
- breathing: inside a beat the strength of rain, snow or dust rises or falls once, never its kind;
- relatives: now and then a beat shows a related mood instead of the one in the book (fog that is ash, a storm that is only lightning);
- interludes: between two beats the sky sometimes takes a detour in the colours of the story's theme;
- encores: when all seems over, an earlier beat may return once.

What gives each weather its time (``stay``, set by the player): it stays that long, counted from the moment it has fully arrived. The length
of a beat in the book only says how it compares to the others. Rare, spectacular weathers stay half as long again, small steps on the way
are left out now and then, and after a strong weather a calm one always follows and stays a little longer, unless the player wants no
quiet stretches (``rests``).

The book names moods and usual weathers. What of them would look like an everyday sky gets a special one instead: ``finer``, given by the
director (wonders.py). Rhythm and order go by what the book says (``drawn``), the sky shows ``look``.

Knows neither the game nor the settings. Time is play time in seconds, given from outside.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from typing import Any

from .daytime import StoryTime, fraction_of

THEMES = ("nature", "dread", "cosmic", "madness")
_BREATHING = ("fall1", "fall2", "fall3")
RELATIVE, DRIFT, INTERLUDE, ENCORE, SKIP = 0.36, 0.7, 0.08, 0.14, 0.3                          # chances
TYPICAL = 3.5                                     # minutes that a beat of the book lasts on average
SMALL = 2.5                                       # and up to so many it is a small step on the way
HIGHLIGHT, REST = 1.5, 1.25                       # so much longer: a rare weather, and the calm after a storm
GLIDE = 8.0                                       # seconds in which the sun goes to another time instead of jumping there
SHORTEST, LONGEST = 4.0, 7.5                      # so many stays a story lasts at least, mostly; after so many it does not go round once more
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

    def fits(self, hour: float, climate: str) -> bool:
        """Whether it may begin by itself at this time and place."""
        return in_hours(hour, self.hours) and (not self.climates or climate in self.climates)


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
    strong: frozenset[str] = frozenset()          # looks after which a calm one follows,
    mild: frozenset[str] = frozenset()            # one of these
    rare: frozenset[str] = frozenset()            # looks that stay longer
    stay: float = 3.0                             # minutes that a weather stays when it is fully there
    rests: bool = True                            # after a storm the sky takes a breath
    finer: Callable[[str, str], str] = lambda look, _theme: look             # a look of the book -> what to show for it here and now
    wardrobe: frozenset[str] = frozenset()        # everything that may answer
    story: Story | None = None
    beat: str = ""
    look: str = ""                                # what the sky shows,
    drawn: str = ""                               # and what the book says
    fade: float = 30.0
    time: StoryTime | None = None
    pace: float = 1.0
    bold: float = 0.0
    recent: list[str] = field(default_factory=list)
    _until: float = 0.0
    _there: float = 0.0                           # when the weather has fully arrived
    _since: float = 0.0
    _breath_at: float = math.inf
    _now: float = 0.0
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

    def candidates(self, names: Collection[str], hour: float, climate: str, anywhere: bool = False) -> list[tuple[Story, float]]:
        """Those of these stories that fit here and now, or, ``anywhere``, all of them, with their weights."""
        found = [(story, story.weight * (0.15 if story.name in self.recent[-8:] else 1.0))                # what was told lately stays quiet for a while
                 for story in self.stories.values() if story.name in names and (anywhere or story.fits(hour, climate))]
        others = [(story, weight) for story, weight in found if story.name not in self.recent[-1:]]
        return others or found                    # the same one twice in a row only when the player has left no other

    def pick(self, names: Collection[str], hour: float, climate: str, anywhere: bool = False) -> Story | None:
        found = self.candidates(names, hour, climate, anywhere)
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
        self.story, self.beat, self.look, self.drawn, self.time, self._breath_at, self._after = None, "", "", "", None, math.inf, ""

    def set_stay(self, minutes: float, now: float) -> None:
        """The player has moved the scale: it counts for the weather that is there, too."""
        if minutes != self.stay and self.story is not None:
            begun = max(self._there, now)         # the way here is no part of it
            self._until, self._breath_at = begun + max(self._until - begun, 0.0) * minutes / self.stay, math.inf
        self.stay = minutes

    def _time_for(self, look: str, minutes: tuple[float, float] = (TYPICAL, TYPICAL)) -> float:
        """Seconds that this weather gets, once it is there: never much less than the player has asked for."""
        kind = min(1.5, max(0.85, sum(minutes) / 2.0 / TYPICAL)) * (HIGHLIGHT if look in self.rare else 1.0)
        return 60.0 * self.stay * max(0.8, kind * self.rng.triangular(0.84, 1.12) * self.pace ** 0.35)

    def _enter(self, name: str, now: float, calm: str = "") -> None:
        """``calm``: the looks of this beat that fit after a storm."""
        assert self.story is not None
        beat = self.story.beats[name]
        self.beat, self._after = name, ""
        self._told.append(name)
        look = self._draw(calm or beat.looks)
        if not calm and self.rng.random() < RELATIVE:
            look = self._relative(look)
        self.fade = self.rng.uniform(*beat.fade)
        self.time = None if self.hands_off else time_of(beat.time)
        self._show(look)
        self._there, stays = now + self.fade, self._time_for(look, beat.minutes) * (REST if calm else 1.0)
        self._until = self._there + stays
        breathes = beat.breathes and self.look in _BREATHING and self.rng.random() < DRIFT
        self._breath_at = self._there + self.rng.uniform(0.8, 0.95) * stays if breathes else math.inf

    def _show(self, look: str) -> None:
        assert self.story is not None
        self.drawn, self.look = look, self.finer(look, self.story.theme)

    def dress_anew(self, now: float) -> bool:
        """The sun has gone down, or the host has come to another region: what was special there is an everyday sky here. The weather that
        takes its place gets its time as well. False when there is nothing better."""
        if self.story is None or (look := self.finer(self.drawn, self.story.theme)) == self.look:
            return False
        self.look, self.fade, self._breath_at = look, self.rng.uniform(20.0, 40.0), math.inf
        self._there = now + self.fade
        self._until = max(self._until, self._there + 0.8 * 60.0 * self.stay)
        return True

    def _relative(self, look: str) -> str:
        family = self.relatives.get(look)
        return self.rng.choice(family) if family else look

    def _go_on(self, name: str, now: float) -> None:
        """To the next beat, sometimes with a detour, or to the end, sometimes with an encore."""
        assert self.story is not None
        long = (now - self._since) / 60.0 / self.stay
        if long > LONGEST:
            name = END
        elif name == END and long < SHORTEST and self.rng.random() < 0.85:
            return self._not_yet(now)
        elif name == END and not self._encore and len(self._told) > 1 and self.rng.random() < ENCORE:
            self._encore = True
            name = self.rng.choice(self._told[1:])
        elif name != END and not self._after:
            name = self._without_small_steps(name)
        palette = self.palettes.get(self.story.theme, "")
        storm = self.rests and self.drawn in self.strong
        if storm and name != END and (calm := self._calm(self.story.beats[name].looks)):
            self._enter(name, now, calm)
        elif storm and (calm := self._calm(palette)):
            self._pause(self._draw(calm), name, now, REST)
        elif name == END:
            self.stop()
        elif not self._after and palette and self.rng.random() < INTERLUDE:
            self._pause(self._draw(self._calm(palette) if self.rests else palette), name, now, 0.8)
        else:
            self._enter(name, now)

    def _not_yet(self, now: float) -> None:
        """Too early for the end: another way, if there is one, else a calm weather, and then we shall see."""
        assert self.story is not None
        ways = " ".join(part for part in self.story.beats[self.beat].next.split() if part.lstrip("!~").partition(":")[0] != END)
        palette = self.palettes.get(self.story.theme, "")
        calm = self._calm(palette) if self.rests else palette
        if ways and not self._after and not (self.rests and self.drawn in self.strong):
            self._enter(self._draw(ways), now)
        elif calm:
            look = self._draw(calm)
            self._pause(look if look != self.drawn else self._draw(calm), END, now, REST if self.rests else 1.0)
        else:
            self.stop()

    def _without_small_steps(self, name: str) -> str:
        """Leaves a short beat out now and then, when something follows it."""
        assert self.story is not None
        beat = self.story.beats[name]
        if sum(beat.minutes) / 2.0 <= SMALL and not beat.time and self.rng.random() < SKIP and (after := self._draw(beat.next)) != END:
            return after
        return name

    def _calm(self, looks: str) -> str:
        """The mild ones of these looks."""
        return " ".join(part for part in looks.split() if part.lstrip("!~").partition(":")[0] in self.mild)

    def _pause(self, look: str, after: str, now: float, share: float) -> None:
        """A weather between two beats."""
        self.fade, self.time = self.rng.uniform(15.0, 40.0), None
        self._show(look)
        self._there, self._breath_at, self._after = now + self.fade, math.inf, after
        self._until = self._there + share * self._time_for(look)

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
            self._breath_at, self._now = math.inf, now
            return self._breathe()
        return False

    def _breathe(self) -> bool:
        """The rain gets a little stronger, or weaker. What it has become gets its time as well."""
        place = _BREATHING.index(self.look) + self.rng.choice((-1, 1))
        if not 0 <= place < len(_BREATHING):
            place = 1
        self.look = self.drawn = _BREATHING[place]
        self.fade = self.rng.uniform(25.0, 60.0)
        self._there = self._now + self.fade
        self._until = max(self._until, self._there + 0.8 * 60.0 * self.stay)
        return True

    # --- between two sessions ------------------------------------------------------------------------------------------------------
    def save(self, now: float) -> dict[str, Any]:
        data: dict[str, Any] = {"recent": list(self.recent)}
        if self.story is not None:
            data |= {"after": self._after, "clock": self.time is not None, "story": self.story.name, "beat": self.beat, "look": self.look, "drawn": self.drawn,
                     "left": round(self.left(now), 1), "pace": round(self.pace, 3), "bold": round(self.bold, 3), "hands_off": self.hands_off}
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
        look, drawn = data.get("look"), data.get("drawn")
        possible = self._possible(story, self.beat)
        if isinstance(drawn, str) and drawn in possible:
            self.drawn = drawn
        if isinstance(look, str) and (look in possible or look in self.wardrobe):
            self.look = look                      # the same sky as before; one that has become an everyday one is changed soon
        if self.time is not None and (self.time.goal is not None or data.get("clock") is False):
            self.time = None                      # a jump is not made twice; a clock that stands or crawls goes on doing so
        after = data.get("after")
        self._after = after if isinstance(after, str) and (after == END or after in story.beats) else ""
        self._until, self._breath_at = max(now + _number(data.get("left"), 5.0, 7200.0, 60.0), self._there + 30.0 * self.stay), math.inf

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
