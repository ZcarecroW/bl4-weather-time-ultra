"""Everything the site says about weathers, stories, times and mixes comes from the mod itself: this writes it to src/data/mod.json.

    python -I site/scripts/export_data.py

Standard library only. Reads the data files of the mod without starting it (its __init__ needs the game)."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "src" / "data" / "mod.json"
TONGUES = ("en", "de")

package = types.ModuleType("weather_time_ultra")
package.__path__ = [str(ROOT / "src" / "weather_time_ultra")]
sys.modules["weather_time_ultra"] = package
sys.path.insert(0, str(ROOT / "pack"))

import recipes  # noqa: E402
from weather_time_ultra import catalog, daytime, presets, stories, story_book  # noqa: E402
from weather_time_ultra.words import LANGUAGES, words_of  # noqa: E402

WORDS = {tongue: words_of(tongue) for tongue in TONGUES}
RECIPES = {recipe.name: recipe for recipe in recipes.ALL}
REGIONS = {"Grasslands_Default_Cycle": "grass", "Grasslands_Start": "grass", "Mountains_Default_Cycle": "snow", "Mountains_Fortress_Default_Cycle": "snow",
           "Shattered_Lands_Default_Cycle": "desert", "Shattered_Lands_Crater_Default_Cycle": "crater", "Prison_Intro": "prison", "Return_From_Elpis": "home"}
CLOUDS = {"fair": 0.25, "pollen": 0.35, "fog": 0.7, "rain_light": 0.6, "rain": 0.8, "rain_heavy": 1.0, "snow": 0.75, "snow_heavy": 1.0, "dust": 0.45, "dust_heavy": 0.8,
          "dust_light": 0.3, "desert": 0.25, "desert_fog": 0.6, "poison": 0.5, "crater": 0.7, "peaks": 0.3, "snow_light": 0.55, "blood": 0.55, "city": 0.35}
# The game's own weathers have no recipe here. Their look, in the same terms, as somebody who has seen them would describe it.
OWN = {
    "blood_rain": ("rain", "rain_heavy", {"rain": 0.8, "rain_colour": (0.62, 0.02, 0.02, 0), "sky_tint": ((0.8, 0.3, 0.28), (0.36, 0.1, 0.1)),
                                          "sky_scatter": (0.8, 0.24, 0.2), "fog": 0.08, "fog_albedo": (170, 60, 54), "wind": 0.5}),
    "spooky": ("fog", "fog", {"fog": 0.18, "fog_albedo": (120, 140, 128), "sky_tint": ((0.5, 0.56, 0.5), (0.18, 0.26, 0.22)), "dry_lightning": 0.4}),
    "poison": ("dust", "dust", {"sand": 0.35, "sand_colour": (0.42, 0.62, 0.1, 1), "sky_scatter": (0.6, 0.8, 0.3), "sky_tint": ((0.8, 0.9, 0.5), (0.26, 0.34, 0.14)),
                                "fog": 0.12, "fog_albedo": (178, 190, 92)}),
    "crater": ("dust", "dust_heavy", {"sand": 1.2, "sand_colour": (0.7, 0.24, 0.1, 1), "dry_lightning": 0.6, "sky_tint": ((0.7, 0.42, 0.3), (0.34, 0.16, 0.1)),
                                      "fog": 0.09, "fog_albedo": (196, 104, 66)}),
}
STRENGTH = {"light_snow": 0.5, "light_dust": 0.5, "light_rain": 1.0}
MOODS = {"calm": "clear", "haze": "pollen", "fog": "foggy", "fall1": "light_rain", "fall2": "rain", "fall3": "heavy_rain", "wild": "thunder_fury"}


def pair(value: Any) -> list[Any]:
    """(day, night) or one value for both."""
    if isinstance(value, tuple) and len(value) == 2:
        return list(value)
    return [value, value]


def colour(value: Any) -> list[float]:
    return [round(float(part), 3) for part in value[:3]]


def sky(name: str) -> dict[str, Any]:
    """What a sky does, in few numbers. The names are short because 174 of them travel to the reader."""
    look = catalog.LOOKS[name]
    if name in OWN:
        carrier, clouds, own = OWN[name]
    else:
        recipe = RECIPES[look.layer if look.needs_file else look.classic]
        middle = recipes.values_of(recipe)        # of what swings
        carrier, clouds, own = recipe.carrier, recipe.clouds, {short: middle.get(short, value) for short, value in recipe.values.items()}
    values = {**recipes.NEUTRAL, **recipes.CARRIERS[carrier], **own}
    scale = STRENGTH.get(name, 1.0)
    bare = not any(values["area3"]) and not any(values["area4"])
    found: dict[str, Any] = {"c": 0.05 if bare else CLOUDS[clouds], "w": round(max(map(float, pair(values["wind"]))), 2)}
    for short, key, tint in (("rain", "rain", "rain_colour"), ("snow", "snow", "snow_colour"), ("dust", "sand", "sand_colour"), ("pollen", "pollen", "pollen_colour")):
        if amount := max(map(float, pair(values[key]))) * scale:
            found[short] = [round(amount, 2), *colour(values[tint])]
    if tint := own.get("sky_tint"):
        found["tint"] = [colour(part) for part in pair(tint)]
    if scatter := own.get("sky_scatter"):
        found["scatter"] = [colour(part) for part in pair(scatter)]
    if "fog" in own:
        found["fog"] = [round(max(map(float, pair(own["fog"]))) * float(own.get("fog_thickness", 1.0)), 3), *[round(part / 255, 3) for part in own.get("fog_albedo", (180, 186, 190))]]
    if bolts := max(float(values["dry_lightning"]), float(values["storm_lightning"])):
        found["bolt"] = bolts
    if "aurora" in own:
        found["aurora"] = [float(part) for part in pair(own["aurora"])]
    if "stars" in own or "sky_sphere" in own:
        found["stars"] = [round(max(float(a), float(b) / 12), 2) for a, b in zip(pair(own.get("stars", (0.0, 0.5))), pair(own.get("sky_sphere", (0.0, 0.0))))]
    if "elpis" in own:
        found["moon"] = [float(part) for part in pair(own["elpis"])]
    if "moon_colour" in own:
        found["moonc"] = [round(part / 255, 3) for part in pair(own["moon_colour"])[1]]
    # how dark the sky is by day. The camera of the game makes up for a weak sun, down to some 60 lux; thin air is black behind any sun
    air, lux = float(pair(own.get("sky_scatter_scale", 1.0))[0]), float(pair(own.get("sun_power", 9000.0))[0])
    dark = min(next((value for limit, value in ((0.006, 0.02), (0.012, 0.1), (0.017, 0.3)) if air <= limit), 1.0), lux / 600.0 if lux <= 60 else 1.0)
    if dark < 1.0:
        found["sun"] = round(dark, 3)
    if own.get("disc_colour") == (0.0, 0.0, 0.0):
        found["black"] = 1
    if "sun_low" in own:
        found["low"] = own["sun_low"]
    if (size := pair(own.get("sun_size", 0.5))[0]) > 4:
        found["size"] = size
    if "sun_kelvin" in own:
        found["k"] = int(max(map(float, pair(own["sun_kelvin"]))))
    for short, key in (("sat", "saturation"), ("con", "contrast"), ("gain", "gain")):
        if key in own:
            found[short] = colour(own[key])
    return found


def said(key: str) -> dict[str, str]:
    return {tongue: WORDS[tongue][key] for tongue in TONGUES}


def named(key: str, about: str = ".about") -> dict[str, Any]:
    return {"name": said(key), "about": said(key + about)}


def looks() -> list[dict[str, Any]]:
    by_layer = {look.layer: look.name for look in reversed(catalog.LOOKS.values()) if look.group == "vanilla"}
    by_layer |= {"M_Clear": "clear", "S_Clear": "clear", "S_Foggy": "foggy", "Global_Snow": "snow", "Global_Dust": "dust", "Global_BLOODRAIN": "blood_rain", "Global_Spooky": "spooky"}
    found = []
    for look in catalog.LOOKS.values():
        entry = {"id": look.name, "group": look.group, "who": "file" if look.needs_file else "dlc" if look.group == "dlc" else "all", **named("look." + look.name),
                 "sky": sky(by_layer[look.layer] if look.base else look.name)}
        if look.base:
            entry["region"] = REGIONS[look.base]
        if look.home and look.group != "dlc":
            entry["home"] = sorted(look.home & set(catalog.OPEN_CLIMATES))
        if look.hour is not None:
            entry["hour"] = look.hour
        found.append(entry)
    return found


def told() -> list[dict[str, Any]]:
    def ways(text: str) -> list[list[Any]]:
        return [[MOODS.get(name, name), weight] for name, weight, _nature in stories.parse(text)]

    def then(text: str) -> list[list[Any]]:
        return [[name, weight] for name, weight, _nature in stories.parse(text)]

    return [{"id": story.name, "theme": story.theme, "name": said("story." + story.name), "say": said(f"story.{story.name}.say"), "moves": story.moves_time,
             "hours": story.hours, "climates": sorted(story.climates),
             "beats": {name: {"looks": ways(beat.looks), "next": then(beat.next), "time": beat.time} for name, beat in story.beats.items()}}
            for story in story_book.BOOK.values()]


def main() -> None:
    data = {
        "languages": list(LANGUAGES.values()),
        "looks": looks(),
        "groups": [{"id": group, **named("group." + group)} for group in catalog.GROUPS],
        "stories": told(),
        "themes": [{"id": theme, **named("theme." + theme)} for theme in stories.THEMES],
        "moments": [{"id": name, "hour": hour, "name": said("moment." + name)} for name, hour in daytime.MOMENTS.items()],
        "loops": [{"id": name, "from": start, "to": end, "speed": speed, "name": said("loop." + name)} for name, (start, end, speed) in presets.LOOPS.items()],
        "mixes": [{"id": name, "tickets": mix, **named("mix." + name)} for name, mix in presets.MIXES.items() if mix],
        "regions": {climate: said("region." + climate) for climate in catalog.OPEN_CLIMATES},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"{len(data['looks'])} weathers, {len(data['stories'])} stories, {len(data['moments'])} times, {len(data['loops'])} loops, {len(data['mixes'])} mixes: {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
