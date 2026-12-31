"""What friends without the weather file see: for each new weather the weather of the game that comes closest, and, where it helps, the base sky of
another region below it. Both reach every player through the game itself.

    python -I pack/make_likeness.py --toolkit "C:/path/to/BL4 Modding Skills"

Compares numbers, by day and by night: colour of the sky and of the horizon, what falls and in which colour, northern lights, stars, fog,
lightning. The numbers of the game's skies are read from the installed game; into the mod only goes the result, names of layers and base skies
(src/weather_time_ultra/likeness.py). A calculation, not an eye: what it finds has to be looked at in the game."""

from __future__ import annotations

import argparse
import math
import os
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent / "src" / "weather_time_ultra"
sys.path.insert(0, str(HERE))
import build_pack  # noqa: E402
import recipes  # noqa: E402

package = types.ModuleType("weather_time_ultra")
package.__path__ = [str(MOD)]
sys.modules["weather_time_ultra"] = package
from weather_time_ultra import catalog, wonders  # noqa: E402

NAMES = {**recipes.SCALARS, **recipes.VECTORS, **{short: name for short, (_kind, name) in recipes.PROPERTIES.items()}}
TIMES = {"day": 2607.0, "night": 5970.0}          # noon and midnight
OWN = {"grass": "Grasslands_Default_Cycle", "snow": "Mountains_Default_Cycle", "desert": "Shattered_Lands_Default_Cycle", "crater": "Shattered_Lands_Crater_Default_Cycle"}
MINE = {"grass": "G_Clear G_Pollen_Light G_Foggy G_Rain_Light G_Rain_Medium G_Rain_Heavy", "snow": "M_Clear M_Snow_Light M_Snow_Medium M_Snow_Heavy",
        "desert": "S_Clear S_Dust_Light S_Dust_Medium S_Dust_Heavy S_Foggy S_Poison", "crater": "S_Clear S_Dust_Light S_Dust_Medium S_Dust_Heavy S_Foggy S_Poison S_Crater"}
UNDER = ("Grasslands_Start", "Return_From_Elpis", "Mountains_Default_Cycle", "Shattered_Lands_Default_Cycle", "Shattered_Lands_Crater_Default_Cycle")
WORTH = 0.2                                       # so much closer another base sky has to come
State = dict[str, "float | tuple[float, ...]"]


# --- the numbers of the game ---------------------------------------------------------------------------------------------------------
def curves(layer: dict) -> dict[str, dict[float | None, object]]:
    found: dict[str, dict[float | None, object]] = {}
    for part, at in ((layer, None), *((key, float(key.get("keytime") or 0.0)) for key in layer.get("keys") or [] if isinstance(key, dict))):
        for kind in ("overridescalarparameters", "overridevectorparameters", "overridepropertyparameters"):
            for item in part.get(kind) or []:
                value = item.get("defaultvalue", item.get("data"))
                if isinstance(value, dict):
                    value = tuple(float(value.get(axis) or 0.0) for axis in ("rgb" if set("rgb") & set(value) else "xyz"))
                elif value is not None:
                    try:
                        value = float(value)
                    except ValueError:
                        continue
                found.setdefault(item.get("parametername") or str(item["id"]).removeprefix("WorldTimeOfDay"), {})[at] = value
    return found


def value_at(points: dict[float | None, object], at: float) -> object:
    """A curve over the day. A number the table leaves out is 0."""
    some = next((value for value in points.values() if value is not None), 0.0)
    zero = tuple(0.0 for _ in some) if isinstance(some, tuple) else 0.0
    keys = sorted((time, zero if value is None else value) for time, value in points.items() if time is not None)
    if not keys:
        return zero if points[None] is None else points[None]
    before, after = next(((a, b) for a, b in zip(keys, keys[1:]) if a[0] <= at <= b[0]), (keys[-1], keys[0]))
    share = ((at - before[0]) % build_pack.DAY_LENGTH) / ((after[0] - before[0]) % build_pack.DAY_LENGTH or 1.0)
    if isinstance(before[1], tuple):
        return tuple(a + (b - a) * share for a, b in zip(before[1], after[1]))
    return before[1] + (after[1] - before[1]) * share


# --- what one sees of it --------------------------------------------------------------------------------------------------------------
def seen(state: State, night: bool) -> dict:
    def get(short: str, usual: object) -> object:
        return state.get(NAMES[short], usual)

    def split(colour: list[float]) -> tuple[list[float], float]:
        """Hue and brightness."""
        middle = max(sum(colour) / 3.0, 1e-6)
        return [part / middle for part in colour], math.log(max(middle, 0.02))

    tint, scatter, kelvin = get("sky_tint", (1.0, 1.0, 1.0)), get("sky_scatter", (0.2, 0.45, 1.0)), get("sun_kelvin", 6500.0)
    sky = [t * (0.3 + 0.7 * (s / (max(scatter) or 1.0)) ** 0.7) for t, s in zip(tint, scatter)]
    warm = 0.0 if night else max(-1.0, min(1.0, (6000.0 - kelvin) / 3500.0))
    light = (1.0 + 0.25 * warm, 1.0, 1.0 - (0.45 if warm > 0 else 0.2) * warm)
    horizon = [0.45 * s + 0.55 * a / 255.0 * k for s, a, k in zip(sky, get("fog_albedo", (180.0,) * 3), light)]
    if night:
        horizon = [(h + 3.0 * g) * (0.6 + 0.4 * m / 255.0) for h, g, m in zip(horizon, get("fog_glow", (0.0,) * 3), get("moon_colour", (200.0, 215.0, 255.0)))]
    return {"sky": split(sky), "horizon": split(horizon), "falls": {
        "rain": (get("rain", 0.0), get("rain_colour", (0.7,) * 3)), "snow": (get("snow", 0.0), get("snow_colour", (0.86,) * 3)),
        "sand": (get("sand", 0.0), get("sand_colour", (0.59, 0.51, 0.39))), "pollen": (get("pollen", 0.0), None)},
        "aurora": math.log1p(get("aurora", 0.1) / 0.8), "stars": math.log1p(max(get("sky_sphere", 2.0) - 2.0, 0.0)),
        "lightning": min(1.0, max(get("dry_lightning", 0.0), get("storm_lightning", 0.0))), "fog": math.log10(max(get("fog", 0.02), 0.002)),
        "dark": 0.0 if night else math.log(max(get("sun_power", 8000.0), 50.0) / 8000.0)}


def apart(a: dict, b: dict, night: bool) -> float:
    found = 0.0
    for part, weight in (("sky", 1.1), ("horizon", 1.2)):
        found += weight * math.dist(a[part][0], b[part][0]) + 0.35 * abs(a[part][1] - b[part][1])
    for what, weight in (("rain", 1.3), ("snow", 1.3), ("sand", 1.1), ("pollen", 0.35)):
        (much, colour), (other, tint) = a["falls"][what], b["falls"][what]
        found += weight * abs(min(much, 1.0) ** 0.6 - min(other, 1.0) ** 0.6)
        if colour and much > 0.05 and other > 0.05:
            found += 0.5 * math.dist([part / (max(colour) or 1.0) for part in colour], [part / (max(tint) or 1.0) for part in tint])
    found += (0.8 if night else 0.4) * abs(a["aurora"] - b["aurora"]) + (0.4 if night else 0.15) * abs(a["stars"] - b["stars"])
    return found + 0.35 * abs(a["lightning"] - b["lightning"]) + 0.45 * abs(a["fog"] - b["fog"]) + 0.12 * abs(a["dark"] - b["dark"])


# --- the choice ------------------------------------------------------------------------------------------------------------------------
def big(recipe: recipes.Recipe, short: str) -> float:
    value = recipes.values_of(recipe)[short]
    return max(value) if isinstance(value, tuple) else value


class Finder:
    def __init__(self, sky: dict) -> None:
        self.bases = {item["layername"]: curves(item) for item in sky["baselayers"]}
        self.layers = {item["layername"]: curves(item) for item in sky["weatherlayers"]}
        self.known = {(base, layer, part): seen(self.state(base, layer, part), part == "night") for base in self.bases for layer in self.layers for part in TIMES}

    def state(self, base: str, layer: str, part: str) -> State:
        return {name: value_at(points, TIMES[part]) for table in (self.bases[base], self.layers.get(layer, {})) for name, points in table.items()}

    def falling(self, layer: str) -> float:
        return max((value_at(points, TIMES["day"]) for short in ("rain", "snow", "sand") if (points := self.layers[layer].get(NAMES[short]))), default=0.0)

    def allowed(self, recipe: recipes.Recipe, climate: str) -> list[str]:
        """What the region has itself, and the few that work everywhere. What falls hard is never answered with a clear sky, and the other way
        round."""
        if recipe.name == "WTU_RainOfFire":
            return ["Global_BLOODRAIN"]           # for the others its red rain would be wrong
        found, falls = MINE[climate].split(), max(big(recipe, short) for short in ("rain", "snow", "sand"))
        if recipe.carrier == "fog" and climate != "snow":
            return [layer for layer in found if layer.endswith("Foggy")]
        if big(recipe, "snow") > 0.45 and climate != "snow":
            found.append("Global_Snow")
        if big(recipe, "sand") > 0.45 and climate in ("grass", "snow"):
            found.append("Global_Dust")
        if falls >= 0.5:
            return [layer for layer in found if self.falling(layer) >= 0.3]
        return [layer for layer in found if self.falling(layer) < 0.2] if falls < 0.08 else found

    def closest(self, look: catalog.Look, recipe: recipes.Recipe) -> dict[str, tuple[str, str]]:
        """climate -> (layer, base sky below it or "")"""
        best = wonders.best(look.name)
        weights = {part: 0.5 if not best else 0.9 if part == best else 0.1 for part in TIMES}
        still = max(big(recipe, short) for short in ("rain", "snow", "sand")) < 0.2 and not look.home
        row = {}
        for climate, own in OWN.items():
            wanted = {}
            for part, night in (("day", 0), ("night", 1)):
                values = {NAMES[short]: value[night] if build_pack.is_pair(value) else value for short, value in recipes.values_of(recipe).items()}
                wanted[part] = seen({**self.state(own, "", part), **{name: value[:3] if isinstance(value, tuple) else float(value) for name, value in values.items()}}, bool(night))

            def score(pair: tuple[str, str]) -> float:
                return sum(weights[part] * apart(wanted[part], self.known[pair[1], pair[0], part], part == "night") for part in TIMES)  # noqa: B023 - used at once

            mine = min(((layer, own) for layer in self.allowed(recipe, climate)), key=score)
            row[climate] = mine[0], ""
            if still:
                other = min(((layer, base) for base in UNDER if base != own and (base != "Return_From_Elpis" or recipe.name in recipes.OVER_ELPIS)
                             for layer in self.allowed(recipe, climate)), key=score)
                if score(mine) - score(other) > WORTH:
                    row[climate] = other
        return row


def covers(name: str, kind: int) -> str:
    """The layers whose sky says yes to this kind everywhere."""
    layers = ["Global_Snow" if kind else "Global_Dust", *(recipe.name for recipe in recipes.ALL if recipes.values_of(recipe)["types"][kind] >= 0.75)]
    rows, row = [], ""
    for layer in layers:
        if len(row) + len(layer) > 130:
            rows, row = [*rows, row], ""
        row += layer + " "
    return f"{name} = frozenset((" + "\n                   ".join(f'"{part}"' for part in (*rows, row.rstrip())) + ").split())\n"


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--toolkit", type=Path, default=os.environ.get("BL4_TOOLKIT"), required="BL4_TOOLKIT" not in os.environ)
    finder = Finder(build_pack.sky_record(Path(ask.parse_args().toolkit), "ToD_World_P"))
    by_layer = {look.layer: look for look in catalog.LOOKS.values() if look.needs_file}
    lines, under = [], 0
    for recipe in recipes.NEW:
        look = by_layer[recipe.name]
        row = finder.closest(look, recipe)
        under += sum(bool(base) for _layer, base in row.values())
        lines.append(f'    "{look.name}": "' + " ".join(layer + ("@" + base if base else "") for layer, base in row.values()) + '",')
    text = '"""For friends without the weather file: the weather of the game that comes closest to each new one, in the grassland, the mountains, the\n' \
        'desert and the crater; behind an @ the base sky that brings it closer still. Made by pack/make_likeness.py from the numbers of both."""\n\n' \
        "from __future__ import annotations\n\nLIKENESS: dict[str, str] = {\n" + "\n".join(lines) + "\n}\n" \
        "# weathers that lay snow or sand on the ground where it does not belong, those of the game too (see cover.py)\n" + covers("SNOWY", 2) + covers("SANDY", 0)
    (MOD / "likeness.py").write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(lines)} weathers, {under} of {4 * len(lines)} with another base sky")


if __name__ == "__main__":
    main()
