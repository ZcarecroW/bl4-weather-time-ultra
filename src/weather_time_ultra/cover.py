"""Snow, sand and ash on the ground: they shall settle slowly and melt away. In the game they are there from one picture to the next.

Why (read in the game's compiled shaders, docs/how-it-works.md): the sky says how much of each kind of weather there is, sand, rain, snow and ash, as one
number for each. Every surface makes a yes or no out of it, halfway: "snow lies here". How thickly it lies is another number, and all kinds share it. In the
grasslands rain always stands there with its full weight, although nobody sees it. So the snow comes halfway through the change, on every wall and
roof at once, and half as thick as it will ever be.

``Cover`` looks at the numbers of the sky as they are now. Shortly before the yes it draws the cover away, then it lets it grow: first where the
ground is flat, last on the slopes. When the weather goes, it is drawn away again before the no. It does not matter who has asked for the weather: the mod,
the game, or the host of a friend. Knows no game functions: ``World.types`` reads, ``World.lay`` writes four values that nothing else in the game changes.
They count for the whole picture, also for mountains far away."""

from __future__ import annotations

import math
from typing import NamedTuple

from .catalog import CRATER, DESERT, GRASS, SNOW
from .likeness import SANDY, SNOWY

KINDS = SAND, RAIN, FLAKES, ASH = range(4)        # the order in the sky's own value,
POURS = 4                                         # and behind them how hard it rains
# what the painted map of the world has in these regions: there the yes comes at a quarter already, and it is there under a clear sky
NATURE = {GRASS: RAIN, SNOW: FLAKES, DESERT: SAND, CRATER: ASH}
YES, YES_AT_HOME = 0.75, 0.25
ROOM = 0.2                                        # before the yes: so much of the way is there to draw the cover away
WAY_OUT = 0.24                                    # after it: so much, seen from the other side, when the weather goes
QUICK = 0.012                                     # between two looks: then more of them are needed
SHARED = 6.0                                      # so quickly a cover that borrows its thickness from the rain is hidden
BORROWED = 2.5                                    # and so many times quicker it comes back: real rain falls on the same ground, and that shall be wet
SOAKS = 6.0                                       # seconds until the ground is wet again
OPENS = 6.0                                       # and the shelter never opens in less, whatever was expected and does not come
CLOSES = 1.0                                      # nor does it close in less, as long as there is time: the sky may turn just before the yes
DOZED = 0.15                                      # seconds: whoever looks more seldom sees late that it goes, and begins from where it is by then
AWAY = 0.4                                        # and this long nobody has looked at all: no body, a loading screen
STEEP = 4.0                                       # so many times quicker than the yes itself nothing changes that comes with it
MISSED = 0.3                                      # more than this could still be seen when the yes came: nobody has looked in time


class Ground(NamedTuple):
    """Four values of the game's material collection."""
    snow: tuple[float, ...]                       # share of the fine normals, which slopes stay free, how sharply, how thick
    sand: tuple[float, ...]
    shelter: float                                # centimetres: how far below a roof the weather still reaches. Above 0 it reaches nothing
    roofs: tuple[float, ...]                      # which of its two maps of roofs a wet ground asks: the last one says how much of the coarse one


UNTOUCHED = Ground((0.66, -0.4, 1.5, 1.5), (0.66, -0.4, 4.0, 2.0), -500.0, (3000.0, 1500.0, 0.0, 0.0))


def _between(value: float) -> float:
    return min(max(value, 0.0), 1.0)


def _by_then(value: float, change: float, above: float, way: float) -> float:
    """What this value will be when the other one has made its way to the yes: all of them go evenly. When the sky all but stands, that says nothing."""
    return value - above * min(max(change / way, -STEEP), STEEP)


def brings(layer: str) -> frozenset[int]:
    """What this weather lays on the ground where it does not belong."""
    return frozenset(kind for kind, layers in ((FLAKES, SNOWY), (SAND, SANDY)) if layer in layers)


class Cover:
    def __init__(self) -> None:
        self._grown: dict[int, float] = {}        # kind -> how much of it has settled, 0 to 1
        self._open: dict[int, float] = {}         # and how much of it could be seen at the last look
        self._lent: dict[int, float] = {}         # and how much of its thickness is the rain's when the yes comes or goes
        self._aired: dict[int, float] = {}        # and how far the shelter is open for it since the yes: from the start if it had nothing borrowed
        self._rest: dict[int | str, tuple[float, float, bool]] = {}          # and how much of it the way out has left, at which place, and if it stood there
        self._reaches: float | None = None        # how far the shelter was open at the last look
        self._before: tuple[float, ...] = ()
        self._home: int | None = None
        self._still = False                       # the last look changed nothing at all
        self.moves = self.hurries = False         # the sky changes just now; and quickly
        self.grows = False                        # something is settling
        self.foreign: frozenset[int] = frozenset()                           # what lies here now and does not belong here by nature

    def forget(self) -> None:
        """Another map, or the mod was off: what lies there now has been there before."""
        self._grown, self._open, self._lent, self._aired, self._rest, self._reaches, self._before = {}, {}, {}, {}, {}, None, ()
        self._still = self.moves = self.hurries = self.grows = False
        self.foreign = frozenset()

    def rests(self, types: tuple[float, ...], home: int | None) -> bool:
        """Everything is as it was at the last look, and that one changed nothing: another one would say the same. So it is most of the time."""
        return self._still and types == self._before and home == self._home

    @property
    def settled(self) -> dict[int, float]:
        return dict(self._grown)

    def step(self, types: tuple[float, ...], home: int | None, passed: float, settles: float, leapt: bool = False) -> Ground:
        """``types``: sand, rain, snow, ash and how hard it rains. ``home``: the kind that belongs to the region where the player stands. ``settles``:
        seconds until everything is covered. ``leapt``: the mod itself has just moved the clock, and the sky has leapt with it."""
        before, self._before = self._before or types, types
        same = types == before and home == self._home and not leapt and passed > 0.0
        was = (dict(self._grown), dict(self._open), dict(self._lent), dict(self._aired), dict(self._rest), self._reaches) if same else None
        self.moves = types != before
        self.hurries = any(abs(new - old) > QUICK for new, old in zip(types, before, strict=True))
        walked, self._home = home != self._home, home
        spread, stays = {FLAKES: 1.0, SAND: 1.0}, {FLAKES: 1.0, SAND: 1.0}                             # how far it has come; how much of it is still there
        reaches, comes = 1.0, any(types[kind] >= (YES_AT_HOME if kind == home else YES) and not self._grown.get(kind, 1.0) for kind in KINDS)
        for kind in (SAND, FLAKES, ASH):
            here, yes, way = types[kind], YES_AT_HOME if kind == home else YES, types[kind] - before[kind]
            lay = self._grown.get(kind, 1.0)
            grown = self._grown[kind] = self._grow(kind, here >= yes, walked, passed / settles, leapt)
            near = _between((here - yes + 0.25) / ROOM)
            as_what = FLAKES if kind == FLAKES else SAND                      # ash is laid like sand
            self._open[kind] = max(1.0 - near, grown)
            spread[as_what] = min(spread[as_what], self._open[kind])
            # below the yes the way in and out is one and the same. Above it snow gets thinner by itself, evenly, and only the last of it needs help; sand would not
            stays[as_what] = min(stays[as_what], self._rests(kind, here - yes, way, passed, WAY_OUT / 3.0 if kind == FLAKES else WAY_OUT))
            lends = self._lends(kind, here - yes, way, types[RAIN], types[RAIN] - before[RAIN], home == RAIN) if near else 0.0
            self._lent[kind] = lends
            borrows = near * _between(SHARED * lends) if lends > 0.01 else 0.0                         # less than that nobody sees
            # with real rain beside it nothing else makes it thinner on the way out; if the rain only just begins, the last half of the way is enough
            out = self._rests(f"air {kind}", here - yes, way, passed, WAY_OUT * (0.5 + 0.5 * _between(2.0 * types[RAIN] - 0.5)))
            if here < yes:
                self._aired[kind], out = 1.0, 0.0
            elif not lay:                         # the yes has just come
                self._aired[kind] = 1.0 if self._open[kind] > MISSED else 1.0 - borrows
            else:                                 # it only ever opens, whatever is expected next
                self._aired[kind] = max(min(1.0, self._aired.get(kind, 1.0) + BORROWED * passed / settles), 1.0 - borrows)
            reaches = min(reaches, self._aired[kind], 1.0 - borrows * (1.0 - out))
        reaches = min(reaches, self._wet(types, before, home, walked, passed, leapt))
        opens = 1.0 if leapt or self._reaches is None else self._reaches + min(passed, DOZED) / OPENS
        closes = 0.0 if leapt or comes or self._reaches is None else self._reaches - max(passed / CLOSES, 1.5 / max(self._looks_left(types, before, home), 1.0))
        if reaches < closes:
            reaches, self.hurries = closes, True
        self.grows = opens < reaches or self.hurries or any(0.0 < grown < 1.0 for grown in self._grown.values()) or any(rest < 1.0 for rest, _last, _stood in self._rest.values())
        self._reaches = reaches = min(reaches, opens)
        self.foreign = frozenset(kind for kind, grown in self._grown.items() if grown > 0.2 and kind not in (home, RAIN))
        self._still = was == (self._grown, self._open, self._lent, self._aired, self._rest, reaches)
        return ground(min(spread[FLAKES], stays[FLAKES]), spread[SAND], stays[SAND], reaches)

    @staticmethod
    def _looks_left(types: tuple[float, ...], before: tuple[float, ...], home: int | None) -> float:
        """So many more looks until the next yes or no, if the sky goes on like this."""
        found = math.inf
        for kind in KINDS:
            above, way = types[kind] - (YES_AT_HOME if kind == home else YES), types[kind] - before[kind]
            if above * way < 0.0:
                found = min(found, -above / way)
        return found

    def _wet(self, types: tuple[float, ...], before: tuple[float, ...], home: int | None, walked: bool, passed: float, leapt: bool) -> float:
        """Wet ground has the same yes and no. Mostly nobody sees it, because it hardly rains at that moment. But when snow comes after a downpour, or a downpour
        after snow, the ground would dry or get wet in one step."""
        yes, way = YES_AT_HOME if home == RAIN else YES, types[RAIN] - before[RAIN]
        above = types[RAIN] - yes
        grown = self._grow(RAIN, above >= 0.0, walked, passed / SOAKS, leapt)
        near = _between((above + 0.25) / ROOM)
        self._open[RAIN] = max(1.0 - near, grown)
        pours = types[POURS]
        if above * way < 0.0:
            pours = max(pours if above > 0.0 else 0.0, _by_then(pours, pours - before[POURS], above, way))
        elif above < 0.0:
            pours = self._lent.get(RAIN, 0.0)
        if near:
            self._lent[RAIN] = pours
        soaked = _between(12.0 * pours - 6.0)     # nothing is wet below one half, and nearly everything soon above it
        out = self._rests(RAIN, above, way, passed, WAY_OUT)
        if above < 0.0:
            self._grown[RAIN] = grown
            return 1.0 - near * soaked
        self._grown[RAIN] = grown = max(grown, 1.0 - soaked)                 # what need not be hidden for the yes is not hidden later either
        return min(grown, 1.0 - soaked * (1.0 - out))

    def _rests(self, what: int | str, above: float, way: float, passed: float, room: float) -> float:
        """How much is left on the way out: from what was there when the sky turned, wherever that was, evenly down to nothing just before the no. Whatever stands
        or comes back is there again after a while."""
        here = max(above - 0.01, 0.0)
        rest, last, stood = self._rest.get(what, (1.0, here, True))
        if above < 0.0:
            rest = 1.0
        elif way >= 0.0:
            rest = min(1.0, rest + max(way / room, passed / OPENS))
        elif here < room and passed < AWAY and not (stood and passed > DOZED):
            rest *= min(here / max(min(last, room), 1e-6), 1.0)
        self._rest[what] = rest, here, way >= 0.0
        return rest

    def _grow(self, kind: int, says_yes: bool, walked: bool, part: float, leapt: bool) -> float:
        grown = self._grown.get(kind)
        if grown is None:
            return 1.0 if says_yes else 0.0
        if not says_yes:
            return 0.0
        if not grown and (walked or self._open[kind] > MISSED and not leapt):
            # only the place is another one, or nobody has looked in time (no body, a long frame, the host's clock has leapt): what one sees now goes on
            return self._open[kind]
        return min(1.0, grown + part)

    def _lends(self, kind: int, above: float, way: float, rain: float, rains: float, at_home: bool) -> float:
        """How much of the thickness is the rain's. What counts is the moment of the yes: both go evenly, so it can be seen coming."""
        def thick(much: float) -> float:
            return _between(2.0 * much) * (1.0 if at_home else _between(2.0 * much - 1.0))
        if above * way < 0.0:                     # on the way to it, from below or from above
            coming = thick(_by_then(rain, rains, above, way))
            return max(coming, thick(rain)) if above > 0.0 else coming
        return thick(rain) if above >= 0.0 else self._lent.get(kind, 0.0)                              # below and not coming: it has just gone, or nothing moves


def _late(way: float, enough: float) -> float:
    """From 0 to 1, but slowly up to ``enough``, where nearly all of it can be seen, and the rest at the end."""
    return enough * way / 0.8 if way < 0.8 else 1.0 - (1.0 - enough) * (1.0 - way) / 0.2


def ground(snow: float, sand: float, sand_stays: float, reaches: float) -> Ground:
    """From 0, nothing to be seen, to 1, exactly the values of the game."""
    own = UNTOUCHED
    fine, slope, sharp, much = own.snow
    # only by the slopes that stay free: high up in the mountains the game itself does not ask for them, so the snow of far peaks stays
    white = (fine, slope - (0.36 * (1.0 - min(snow, 1.0)) / 0.9 if snow >= 0.1 else 0.66 - 3.0 * snow), sharp, much)
    fine, slope, sharp, much = own.sand
    yellow = (fine, slope - 0.5 * (1.0 - sand), sharp, much * sand ** 1.5 * sand_stays)
    # the shelter: from 10 metres above the ground, where the weather reaches nothing, down to the ground, and from there to the 5 metres of the game
    shelter = 1000.0 * (1.0 - reaches / 0.2) if reaches < 0.2 else own.shelter * _late((reaches - 0.2) / 0.8, 0.45)
    # near the eye wet ground asks a finer map, which knows nothing of the shelter, until snow or sand says yes. So that it does not dry in that moment, it goes
    # over to the coarse one beforehand
    return Ground(white, yellow, shelter, (*own.roofs[:3], 1.0 - reaches))
