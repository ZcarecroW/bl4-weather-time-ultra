"""Turns recipes.py into layers of the game's sky and builds the optional weather file.

    python -I pack/build_pack.py --toolkit "C:/path/to/BL4 Modding Skills" [--out build/pack]

The toolkit (private, standard library only) reads the installed game and writes the pak; this script only decides what goes
into it. Nothing of the game is copied: the layers hold the numbers of recipes.py, the parameter ids the game needs to find
its own parameters again, and references to cloud assets of the base game.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import recipes  # noqa: E402

LAYER = "oak2.proto_352400"
BUILD = 26007962
# Every map that one plays under a sky. Vaults, fortresses and the skies of cutscenes are left alone.
CYCLES = ("ToD_World_P", "ToD_Cowbell_P", "ToD_Harmonica", "ToD_Banjo", "ToD_Cello_P", "ToD_Mandolin_P", "ToD_Harp_P", "ToD_Tuba",
          "ToD_Raid1_P", "ToD_Raid2", "ToD_City", "ToD_Viola_P")
# The base skies a weather can lie over. Whatever a weather changes has to be stated there, or it would stay as it is until the map ends.
UNDER = {"ToD_World_P": ("Grasslands_Default_Cycle", "Mountains_Default_Cycle", "Mountains_Fortress_Default_Cycle", "Shattered_Lands_Default_Cycle",
                         "Shattered_Lands_Crater_Default_Cycle"),
         "ToD_Cowbell_P": ("VotD_Default_Cycle",), "ToD_Harmonica": ("Harmonica_Solstice", "Harmonica_Night", "Harmonica_Boss_Phase1", "Harmonica_Boss_Phase2"),
         "ToD_Banjo": ("Banjo_Default_Cycle_Snow",), "ToD_Cello_P": ("Cello_Default_Cycle",), "ToD_Mandolin_P": ("Mandolin_Default_Cycle",),
         "ToD_Harp_P": ("Harp_Default_Cycle",), "ToD_Tuba": ("Tuba_Default_Cycle",), "ToD_Raid1_P": ("Raid1_Default_Cycle",),
         "ToD_Raid2": ("Raid2_Default_Cycle_Base",), "ToD_City": ("City_Default_New EV",), "ToD_Viola_P": ("Viola_Cove_Sunrise",)}
# Seconds of the game's day of 6730 s. Between DUSK and NIGHT the game swaps sun and moon in a dark gap (light colour 1,1,1).
DAY_LENGTH = 6730.0
DAY_FROM, DAY_TO, NIGHT_FROM, NIGHT_TO, MORNING = 1.0, 4800.0, 5235.0, 6544.0, 6700.0
# The brightness of the sun follows the gap, or the evening would flash.
LIGHT_KEYS = ((1.0, "day"), (5180.0, "day"), (5220.0, "night"), (6583.9, "night"), (6640.0, "day"))
PAIR_KEYS = ((DAY_FROM, "day"), (DAY_TO, "day"), (NIGHT_FROM, "night"), (NIGHT_TO, "night"), (MORNING, "day"))
LIGHTS = {"sun_power"}
# The glow around the sun is a brightness of its own: as in every sky of the game it is out while sun and moon change places.
GLOW_KEYS = ((1.0, "day"), (4700.0, "day"), (5080.0, "off"), (5225.0, "off"), (5300.0, "night"), (6500.0, "night"), (6580.0, "off"), (6620.0, "off"), (6715.0, "day"))
GLOWS = {"halo", "sun_bloom"}
SOUND = {"rain": "Rain", "snow": "Snow", "dust": "Sandstorm"}
STATE_IDS = {
    "Rain": ("-985178845", "1294551850", "1551929763", "-116151580"),
    "Snow": ("270442130", "1321324072", "911927740", "-922929006"),
    "Sandstorm": ("-678832717", "1280662770", "2117192092", "-1505722440"),
}
TYPE = "Asset'/Script/GbxTimeOfDay.TimeOfDay{}'"


def number(value: float) -> str:
    return f"{float(value):.6f}"


def is_pair(value: object) -> bool:
    """(day, night): two numbers or two colours. A colour itself has three or four numbers."""
    return isinstance(value, tuple) and len(value) == 2


def _colour(value: tuple) -> dict[str, str]:
    r, g, b, a = (*value, 1.0)[:4]
    return {"r": number(r), "g": number(g), "b": number(b), "a": number(a)}


def _property(short: str, value: object) -> dict:
    kind, name = recipes.PROPERTIES[short]
    if kind == "Float":
        data: object = number(value)
    elif kind == "Boolean":
        data = bool(value)
    elif kind == "LinearColor":
        data = _colour(value)
    elif kind == "Color":
        r, g, b, a = (*value, 255)[:4]
        data = {"b": str(int(b)), "g": str(int(g)), "r": str(int(r)), "a": str(int(a))}
    else:
        data = dict(zip("xyzw", map(number, value), strict=True))
    return {"structtype": TYPE.format("PropertyParameter" + kind), "data": data, "id": "WorldTimeOfDay" + name}


def _lists(values: dict, ids: dict[str, dict]) -> dict[str, list]:
    """The three override lists of a layer or a key."""
    out: dict[str, list] = {"overridescalarparameters": [], "overridevectorparameters": [], "overridepropertyparameters": []}
    for short, value in values.items():
        if (name := recipes.SCALARS.get(short)) is not None:
            out["overridescalarparameters"].append({"defaultvalue": number(value), "parametername": name, "id": ids[name]})
        elif (name := recipes.VECTORS.get(short)) is not None:
            out["overridevectorparameters"].append({"defaultvalue": _colour((*value, 0.0)[:4]), "parametername": name, "id": ids[name]})
        else:
            out["overridepropertyparameters"].append(_property(short, value))
    return {key: items for key, items in out.items() if items}


def stated(cycle: str, sky: dict) -> set[str]:
    """Which of the FRESH values every base sky of this map states itself."""
    found = {item["layername"]: item for item in sky.get("baselayers") or [] if isinstance(item, dict)}
    if missing := sorted(set(UNDER[cycle]) - set(found)):
        sys.exit(f"{cycle}: base skies the game does not have any more: {missing}")

    def named(base: dict) -> set[str]:
        parts = [base, *(key for key in base.get("keys") or [] if isinstance(key, dict))]
        return {str(item["id"]) for part in parts for item in part.get("overridepropertyparameters") or [] if isinstance(item, dict)}
    everywhere = set.intersection(*(named(found[name]) for name in UNDER[cycle]))
    return {short for short in recipes.FRESH if "WorldTimeOfDay" + recipes.PROPERTIES[short][1] in everywhere}


def layer(recipe: recipes.Recipe, ids: dict[str, dict], length: float, fresh: set[str] | frozenset[str] = recipes.FRESH) -> dict:
    """One layer of the game. Pairs become keys at the times of the day, everything else holds all day. ``fresh``: see ``stated``."""
    values = {short: value for short, value in recipes.values_of(recipe).items() if short not in recipes.FRESH or short in fresh}
    if "sun_kelvin" in values:
        values.setdefault("sun_use_kelvin", True)
    pairs = {short: value for short, value in values.items() if is_pair(value)}
    fixed = {short: value for short, value in values.items() if short not in pairs}
    first = {short: value[0] for short, value in pairs.items()}
    stretch = length / DAY_LENGTH
    keys: list[dict] = [{"structtype": TYPE.format("CloudscapeKey"), "cloudscapedata": recipes.CLOUDS[recipe.clouds],
                         "transitiontime": number(recipe.in_seconds)}]
    moments: dict[float, dict] = {}
    for short, (day, night) in pairs.items():
        off = tuple(0.0 for _ in day) if isinstance(day, tuple) else 0.0
        for at, phase in LIGHT_KEYS if short in LIGHTS else GLOW_KEYS if short in GLOWS else PAIR_KEYS:
            moments.setdefault(at, {})[short] = {"day": day, "night": night, "off": off}[phase]
    for at in sorted(moments):
        keys.append({"structtype": TYPE.format("ParameterKey"), **_lists(moments[at], ids), "keytime": number(at * stretch)})
    result = {"layername": recipe.name, "defaultweatherlayer": "None", **_lists({**fixed, **first}, ids), "keys": keys,
              "bisweatherlayer": True}
    if (state := SOUND.get(recipe.carrier)) is not None:
        result["weatherstate"] = {"statename": state, "stateid": dict(zip("abcd", STATE_IDS[state], strict=True))}
    return result


def sky_record(toolkit: Path, cycle: str) -> dict:
    run = subprocess.run([sys.executable, "-I", str(toolkit / "tools" / "bl4.py"), "data", "show", "timeofdaycycle", cycle, "--resolved"],
                         capture_output=True, text=True, encoding="utf-8", check=False)
    if run.returncode or "{" not in run.stdout:
        sys.exit(f"{cycle}: {run.stderr or run.stdout}")
    return json.loads(run.stdout[run.stdout.index("{"):])


def ids_of(world: dict, skies: dict[str, dict]) -> dict[str, dict]:
    """Parameter -> its id, from the open world, whose list is complete. The lists of the other skies are shorter, but they are only there for
    Gearbox's editor: Harmonica's own layers use 135 parameters that are missing in Harmonica's list (stars, aurora, moon). All skies write
    into the same collection, so the ids are the same everywhere; that is checked here."""
    found: dict[str, dict] = {}
    for sky in (world, *skies.values()):
        if sky.get("parametercollection") != world["parametercollection"]:
            sys.exit(f"{sky.get('timeofdaycycle')}: another parameter collection than the open world")
        for kind in ("allowedscalarparameters", "allowedvectorparameters"):
            for item in sky.get(kind) or []:
                if isinstance(item, dict) and found.setdefault(item["parametername"], item["id"]) != item["id"]:
                    sys.exit(f"{sky.get('timeofdaycycle')}: {item['parametername']} has another id than in the open world")
    if missing := sorted({*recipes.SCALARS.values(), *recipes.VECTORS.values()} - set(found)):
        sys.exit(f"parameters the game does not know any more: {missing}")
    return found


def edit(cycle: str, sky: dict, ids: dict[str, dict]) -> dict:
    taken = {item["layername"] for item in sky.get("weatherlayers") or []}
    if clash := sorted(taken & {recipe.name for recipe in recipes.ALL}):
        sys.exit(f"{cycle}: the game has layers with our names: {clash}")
    fresh = stated(cycle, sky)
    if left_out := sorted(recipes.FRESH - fresh):
        print(f"{cycle}: without {', '.join(left_out)}")
    layers = [layer(recipe, ids, float(sky.get("cyclelength") or DAY_LENGTH), fresh) for recipe in recipes.ALL]
    base = {"type": "timeofdaycycle", "entry": cycle, "path": ["weatherlayers"], "value": layers}
    return {**base, "op": "append"} if taken else {**base, "op": "set", "new": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--toolkit", type=Path, default=os.environ.get("BL4_TOOLKIT"), help="folder of the BL4 toolkit (or BL4_TOOLKIT)")
    parser.add_argument("--out", type=Path, default=HERE.parent / "build" / "pack")
    args = parser.parse_args()
    if args.toolkit is None:
        parser.error("--toolkit or the environment variable BL4_TOOLKIT is needed")
    with ThreadPoolExecutor(6) as pool:
        skies = dict(zip(CYCLES, pool.map(lambda cycle: sky_record(Path(args.toolkit), cycle), CYCLES), strict=True))
    ids = ids_of(skies[CYCLES[0]], skies)
    mod = {"name": "WeatherTimeUltra", "author": "ZcarecroW", "version": "0.16.0", "build": BUILD, "layer": LAYER,
           "notes": "Adds the WTU_ weathers to the skies of the open world and the DLC maps. Changes nothing the game has.",
           "edits": [edit(cycle, sky, ids) for cycle, sky in skies.items()]}
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out / "mod.json"
    source.write_text(json.dumps(mod, separators=(",", ":")), encoding="utf-8")
    print(f"{source}: {len(recipes.ALL)} weathers for {len(CYCLES)} skies")
    return subprocess.run([sys.executable, "-I", str(Path(args.toolkit) / "tools" / "bl4.py"), "layer", "build", str(source), "-o", str(args.out)],
                          check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
