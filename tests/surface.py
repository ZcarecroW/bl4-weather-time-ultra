"""What lies on the ground, as the materials of the game work it out: own words for the arithmetic read in its compiled shaders (docs/how-it-works.md).

Two steps. Every surface of the world [M_World, M_Landscape_*, M_Foliage_Grass_, the far landscape] works out how thickly it is covered and which kinds of
weather there are at all: the first is a number that all kinds share, the second a yes or no for each. Then one pass over the whole picture
[PP_SSD_Weather_All] paints wherever there is a yes, as strongly as the number says, and only where the weather reaches. The sky has one set of numbers for
the whole picture, the one of the region where the player stands.
"""

from __future__ import annotations

import random
import struct
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[1]


def single(*numbers: float) -> tuple[float, ...]:
    """As the game keeps them: 32 bits."""
    return struct.unpack(f"{len(numbers)}f", struct.pack(f"{len(numbers)}f", *numbers))


# the values of the collection MPC_World that matter here, as the game ships them
SHIPPED: dict[str, Any] = {"Weather Types Global Offset": (0.0, 0.0, 0.0, 0.0), "Snow Masking Controls": single(0.66, -0.4, 1.5, 1.5),
                           "Sand Masking Controls": single(0.66, -0.4, 4.0, 2.0), "OcclusionOffset": -500.0,
                           "Weather Oclcusion Type Controls": single(3000.0, 1500.0, 0.0, 0.0)}
HOME = {"Grasslands_Default_Cycle": 1, "Mountains_Default_Cycle": 2, "Shattered_Lands_Default_Cycle": 0, "Shattered_Lands_Crater_Default_Cycle": 3}
# (sand, rain, snow, ash), snowfall, blowing sand, rain that falls. Vanilla layers that say nothing about the kinds leave those of the base sky
PLAIN = (0.5, 0.5, 0.5, 0.5)
VANILLA = {"Global_Snow": ((0, 0, 1, 0), 1.0, 0.0, 0.0), "Global_Dust": ((1, 0, 0, 0), 0.0, 1.0, 0.0), "Global_BLOODRAIN": ((0, 1, 0, 0), 0.0, 1.0, 1.0),
           "Global_Spooky": ((0.5, 0, 0.5, 0), 0.0, 1.0, 1.0), "M_Snow_Light": (PLAIN, 0.33, 0.0, 0.0), "M_Snow_Medium": (PLAIN, 0.45, 0.0, 0.0),
           "M_Snow_Heavy": (PLAIN, 1.0, 0.0, 0.0), "S_Dust_Light": (PLAIN, 0.0, 0.14, 0.0), "S_Dust_Medium": (PLAIN, 0.0, 0.7, 0.0), "S_Dust_Heavy": (PLAIN, 0.0, 1.0, 0.0),
           "S_Crater": (PLAIN, 1.0, 1.0, 0.0), "G_Rain_Light": (PLAIN, 0.0, 0.0, 0.558), "G_Rain_Medium": (PLAIN, 0.0, 0.0, 0.65), "G_Rain_Heavy": (PLAIN, 0.0, 0.0, 1.0)}
FLAT, WALL = 1.0, 0.0


class Spot(NamedTuple):
    """Something in the picture. ``home``: what the map is painted with there; None: as under the player's feet."""
    up: float = FLAT                              # a flat ground or a wall
    home: int | None = None
    height: float | None = None                   # centimetres above the sea; None: as usual in this region
    far: float = 1000.0                           # centimetres from the eye


GROUND, WALLS, PEAK = Spot(), Spot(up=WALL), Spot(home=2, height=37000.0, far=100000.0)
USUAL = {0: 9000.0, 1: 8000.0, 2: 30000.0, 3: 12000.0}


def cut(value: float) -> float:
    return min(max(value, 0.0), 1.0)


@lru_cache(None)
def falls(layer: str) -> tuple[tuple[float, ...], float, float, float]:
    if not layer.startswith("WTU_"):
        return VANILLA.get(layer, (PLAIN, 0.0, 0.0, 0.0))
    if str(ROOT / "pack") not in sys.path:
        sys.path.insert(0, str(ROOT / "pack"))
    import recipes
    values = recipes.values_of(next(recipe for recipe in recipes.ALL if recipe.name == layer))
    snow, sand, rain = (value[0] if isinstance(value, tuple) else value for value in (values["snow"], values["sand"], values["rain"]))
    return tuple(map(float, values["types"])), snow, sand, rain


def blend(mix: dict[str, float]) -> tuple[Any, ...]:
    """What the sky says while one weather goes over into another."""
    rows = [(part, falls(layer)) for layer, part in mix.items()]
    return tuple(sum(part * row[0][i] for part, row in rows) for i in range(4)), *(sum(part * row[i] for part, row in rows) for i in (1, 2, 3))


def _spots() -> list[tuple[float, float, float]]:
    """(fine noise, coarse noise, how even): 5, 50 and 95 of 100 spots of the game's noise lie below 0.05, 0.25 and 0.49."""
    rng = random.Random(4)
    return [(rng.betavariate(2.1, 5.5), rng.betavariate(2.1, 5.5), min(1.0, rng.gauss(0.93, 0.05))) for _ in range(40)]


SPOTS = _spots()


def seen(kinds: tuple[Any, ...], home: int | None, values: dict[str, Any], where: Spot = GROUND) -> list[tuple[float, float]]:
    """For each spot how strongly snow or sand covers it, and how wet it is, both 0 to 1."""
    types, snowfall, blowing, pouring = kinds
    home = where.home if where.home is not None else home
    (_, sand_y, sand_z, sand_w), (_, snow_y, snow_z, snow_w) = values["Sand Masking Controls"], values["Snow Masking Controls"]
    near_ends, fades, none, coarse_map = values["Weather Oclcusion Type Controls"]
    sand, rain, snow, ash = (cut(2 * kind) * cut(cut(2 * (kind - 0.5)) + (home == i)) for i, kind in enumerate(types))
    yes_sand, yes_rain, yes_snow = round(sand) or round(ash), round(rain), round(snow)
    height = where.height if where.height is not None else USUAL.get(home, 8000.0)
    low, high = cut((height - 2500) / 20000), cut((height - 17000) / 20000)
    asks_the_coarse = max(cut((1 - cut(none)) * cut((where.far - near_ends) / fades) + cut(coarse_map)), yes_snow, yes_sand)
    open_sky, found = cut(-values["OcclusionOffset"] / 500.0), []
    for fine, coarse, even in SPOTS:
        flat = where.up * even
        rough = (2 - cut(coarse + 0.1 * (fine - 0.5))) / 2
        dust = cut(max(sand, ash) * cut(1.5 * (fine + 0.33 * (coarse - fine)) + blowing)) * cut((flat + sand_y) * sand_z)
        always = cut(low - cut(1.5 * (snow * (1 - 2 * coarse) + coarse)))
        white = cut(cut(max(high, snowfall) + always) * snow) * cut((flat + snow_y * (1 - high)) * snow_z)
        thick = max(cut(rain * cut(flat + 0.75)), cut((2 * dust - rough) * sand_w), cut((2 * white - rough) * snow_w))
        reached = 1.0 + asks_the_coarse * (cut(2 * (1.5 * open_sky - coarse * coarse)) - 1.0)
        soaked = cut(1.33 * cut(3 * cut(2 * pouring - 1) - coarse * coarse))
        found.append(((thick if yes_sand or yes_snow else 0.0) * reached, soaked * yes_rain * thick * reached))
    return found


class Watch:
    """Looks at one place with every picture: how much of it is covered, how wet it is, and the largest step from one picture to the next."""

    def __init__(self, game: Any, where: Spot = GROUND, machine: Any = None) -> None:
        self.game, self.where, self.machine = game, where, machine or game.sky
        self.curve: list[tuple[float, float]] = []
        self.wet: list[float] = []
        self._last: list[tuple[float, float]] | None = None
        self.leap = self.spot_leap = self.wet_leap = 0.0                      # of all of it; of one spot; of the wetness

    def look(self) -> float:
        base, own = self.game.under_foot
        kinds = self.game.kinds if self.machine is self.game.sky else blend(self.machine._mix(base))
        spots = seen(kinds, HOME.get(own), self.machine.materials, self.where)
        much, wet = (sum(spot[i] for spot in spots) / len(spots) for i in (0, 1))
        self.step = self.wet_step = 0.0
        if self._last is not None:
            self.spot_leap = max(self.spot_leap, max(abs(new[0] - old[0]) for new, old in zip(spots, self._last, strict=True)))
            self.step, self.wet_step = abs(much - self.curve[-1][1]), abs(wet - self.wet[-1])
            self.leap, self.wet_leap = max(self.leap, self.step), max(self.wet_leap, self.wet_step)
        self._last = spots
        self.curve.append((self.game._now, much))
        self.wet.append(wet)
        return much

    @property
    def now(self) -> float:
        return self.curve[-1][1]

    @property
    def least(self) -> float:
        return min(much for _at, much in self.curve)


class Warden(Watch):
    """Looks on while somebody plays at random, and knows two promises: as long as the sky goes slowly the ground never leaps, neither its snow nor its
    wetness, and when nothing has changed for as long as snow needs to settle, the values are exactly those of the game."""

    def __init__(self, game: Any) -> None:
        super().__init__(game)
        self.pops: list[str] = []
        self._before: tuple[Any, ...] = ()
        self._calm = self._still = 0.0            # seconds since the sky, the place or the mod last did something quick; since it did anything
        self._at, self._pace, self._short, self._turned, self._clock = game._now, 0.0, 0.0, [1.0] * 4, game.sky.now

    def look(self) -> float:
        game, settles = self.game, self.game.settings.settle.value
        frame, self._at = game._now - self._at, game._now
        looks_after = game.mod.is_enabled and settles > 0
        now = (game.under_foot, id(game.sky), looks_after, settles, *game.kinds[0], *game.kinds[1:])
        self._pace = max(abs(new - old) for new, old in zip(now[4:8], self._before[4:8], strict=True)) if self._before else 0.0
        # turned back a hair above the yes (not: came down to it): with only two or three pictures left nobody can do it softly. How much of the rest went in one
        gone = [0.0]
        for i, (new, old) in enumerate(zip(now[4:8], self._before[4:8], strict=True) if self._before else ()):
            above = old - (0.25 if i == HOME.get(game.under_foot[1]) else 0.75)
            if new >= old:
                self._turned[i] = new - old + above
            elif 0.0 < above <= self._turned[i] < 0.05:
                gone.append(min((old - new) / above, 1.0))
        self._short, before = max(gone), self._short                         # the mod sees it one picture later
        self._pours = abs(now[-1] - self._before[-1]) if self._before else 0.0                         # rain that begins wets the ground quickly, in the game too
        leapt, self._clock = abs((game.sky.now - self._clock + 0.5) % 1.0 - 0.5) > 0.004, game.sky.now                          # the whole picture leaps then
        quick = frame > 0.15 or leapt or now[:4] != self._before[:4] or any(abs(new - old) > 0.04 for new, old in zip(now[4:], self._before[4:], strict=True))
        self._still = self._still + frame if now == self._before and game.pc.Pawn is not None else 0.0
        self._calm, self._before = 0.0 if quick else self._calm + frame, now
        much = super().look()
        # a change of five seconds takes the snow along in less than one: the shelter has 0.24 of the way for it, and one sees less than half of what it does
        most = 0.12 + 10.0 * self._pace + max(self._short, before)
        # without a body the mod has no turn: then snow comes and goes as the game does it. But when the body is back, it must not be taken away again
        if looks_after and self._calm > 1.2 and game.pc.Pawn is not None:
            for what, step, limit in (("the snow or sand", self.step, most), ("the wetness", self.wet_step, most + 8.0 * self._pours)):
                if step > limit:
                    self.pops.append(f"{what} leaps by {step:.2f}: {game.kinds}")
        del self.curve[:-2], self.wet[:-2]
        return much

    def complaints(self) -> list[str]:
        settled = self.game.sky.materials == SHIPPED
        if not settled and (not self.game.mod.is_enabled or self.game.settings.settle.value <= 0 and self._calm > 3.0 or self._still > self.game.settings.settle.value + 3.0):
            return [*self.pops, f"values stay behind on the ground: {self.game.sky.materials}, {self.game.kinds}"]
        return self.pops
