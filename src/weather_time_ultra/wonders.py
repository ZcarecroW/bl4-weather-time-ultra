"""While stories rule the sky, no weather looks like an everyday one: this file knows which weathers do, here and now, and what to show instead.

The book speaks in moods: "calm" there means that the sky takes a breath, not that it is dull. So a calm chapter becomes an aurora, a light rain
a golden one. What takes its place depends on the theme of the story, on the place (rain, snow or dust), and on the sun: an aurora at noon and
an eclipse at midnight are hardly to be seen.

Quiet stretches have weathers of their own, made for nothing else (the group "quiet"). In calm chapters of a story they mix with gentle older
ones. For players who have switched quiet stretches off, calm chapters become bold ones instead.

Without the weather file there are the combinations of the open world. Where the game has nothing of the kind, the weather stays as it is.
"""

from __future__ import annotations

import random
from collections.abc import Collection
from typing import NamedTuple

from .catalog import _BASES, _CLASSIC, _NATURE, LOOKS, MOODS, resolve

QUIET = "quiet"
DAY, NIGHT, BOTH = "day", "night", "both"        # the part of the day in which the weather will be seen
NEAR = 2.5                                        # hours that a combination may be away from the time that suits it


class Place(NamedTuple):
    """Where the host stands, and what the settings allow there."""
    sky: str
    climate: str
    logic: bool
    file: bool


def _layers(names: str) -> frozenset[str]:
    return frozenset(LOOKS[name].layer for name in names.split())


# What the game itself shows all day long, also in the version of the weather file, and those of the new ones that are hardly different
EVERYDAY = (frozenset(layer for ladder in _NATURE.values() for layer in ladder) - {"S_Poison", "S_Crater", "V_Snow_Blizzard", "Volcano"}
            | set(_CLASSIC.values()) | {"WTU_Snow", "WTU_Snowstorm", "WTU_Dust", "WTU_Sandstorm", "WTU_Neutral"}
            | _layers("crystal_air bright_night overcast faded_photo nordic_light sleet"))
# At the other time of day these are an ordinary sky with a tint (tests/test_wonders.py compares it with the numbers of the recipes)
_BY = {DAY: frozenset("golden_hour cathedral_light indian_summer blue_giant eclipse ring_of_fire heat_wave frosty_morning april_squall ink_sky hard_light giant_sun watercolour "
                       "honey_light dandelions forest_light cloud_ceiling pale_sun thin_air moon_at_noon".split()),
       NIGHT: frozenset("aurora star_ocean blood_moon elpis_glow crimson_aurora violet_aurora midnight_sun harvest_moon ice_moon jade_moon new_moon "
                        "comet_night moonlit_snow moon_halo silver_shafts glow_worms river_of_stars ghost_lights black_pearl velvet_night opal_night "
                        "sea_of_light paper_lanterns plankton".split())}

# kind of weather -> theme -> what can take its place, with weights
_QUIET = {
    "nature": "giant_sun:2 watercolour:2 honey_light:2 dandelions:2 forest_light:3 cloud_ceiling:2 pearl_sky:2 diamond_dust:2 lavender_haze:2 first_light:2 lagoon "
              "snow_globe:2 moon_halo:3 silver_shafts:3 glow_worms:3 river_of_stars:3 opal_night",
    "dread": "pale_sun:3 red_haze:3 held_breath:3 ink_painting:2 ember_drift:2 ghost_lights:3 black_pearl:3 silver_shafts",
    "cosmic": "thin_air:3 day_aurora:3 moon_at_noon:3 amethyst:3 pearl_sky first_light velvet_night:3 opal_night:3 sea_of_light:3 river_of_stars:3 moon_halo",
    "madness": "oil_rainbow:3 cotton_candy:3 lava_lamp:3 hourglass:2 lagoon giant_sun paper_lanterns:4 plankton:4",
}
_GENTLE = {
    "nature": "golden_hour:3 cathedral_light:3 indian_summer:2 mint_morning:2 cherry_blossoms:2 vault_light stardust aurora:3 harvest_moon:2 "
              "ice_moon:2 star_ocean:2 midnight_sun comet_night",
    "dread": "copper_sky:2 sepia:2 silent_film polar_night:2 charged_fog eclipse:2 blue_hour blood_moon:3 crimson_aurora:2 elpis_glow",
    "cosmic": "stardust:3 vault_light:2 siren_sky:2 nebula:2 blue_hour:2 star_ocean:3 aurora:2 elpis_glow:2 comet_night:2 ice_moon jade_moon violet_aurora",
    "madness": "pastel_dream:3 dream_sequence:3 bubblegum_fog:2 vaporwave:2 cherry_blossoms:2 mint_morning sepia",
}
_BOLD = {
    "nature": "nebula siren_sky:2 polar_night:2 vault_light:2 red_giant blue_giant:3 eclipse:2 aurora:2 violet_aurora:3 crimson_aurora:2 solar_storm:2",
    "dread": "orange_world:2 polar_night:2 deep_space underwater silent_film red_giant:2 toxic_spores ring_of_fire:3 eclipse:3 blood_moon:3 crimson_aurora:3",
    "cosmic": "deep_space:3 nebula:3 siren_sky:2 polar_night:2 ultraviolet:2 vaporwave:2 eclipse:2 ring_of_fire:2 blue_giant:2 solar_storm:2 violet_aurora:2 comet_night",
    "madness": "orange_world:3 ultraviolet:3 vaporwave:3 underwater:2 silent_film:2 toxic_spores nebula siren_sky deep_space red_giant",
}
_FOG = {
    "nature": "low_mist:3 milk_fog:2 mint_morning:2 cathedral_light:2", "dread": "horror_night:3 charged_fog:3 silent_ash:3 toxic_spores:2 underwater",
    "cosmic": "charged_fog:2 dream_sequence:2 milk_fog low_mist underwater:2", "madness": "bubblegum_fog:3 dream_sequence:2 milk_fog toxic_spores:2",
}
_FALL = {
    "nature": "golden_rain:3 april_squall:3 emerald_rain:2 purple_rain", "dread": "soot_fall:3 noir:3 volcanic_ash:2 mud_rain front_line red_snow:2",
    "cosmic": "phase_storm:3 purple_rain:2 eridium_dust:2 golden_glitter:2 neon_rain", "madness": "candy_rain:3 confetti:3 golden_rain:2 neon_rain:2 emerald_rain golden_glitter",
}
_STORM = {
    "nature": "thunder_fury:3 monsoon:2 cloudburst:2 hurricane:2 warm_downpour", "dread": "black_rain:3 rain_of_fire:2 slag_storm:2 hurricane acid_storm blood_rain:2",
    "cosmic": "spark_storm:3 slag_storm:2 phase_storm:2 thunder_fury", "madness": "acid_storm:3 slag_storm:2 spark_storm:2 rain_of_fire black_rain thunder_fury",
}
# snow and dust stay snow and dust, whatever the theme: a story about winter tells of winter
_SNOW, _BLIZZARD = "turquoise_snow:3 frosty_morning:2 moonlit_snow:3 stardust", "whiteout:3 ice_storm:3 thundersnow:3 spark_storm"
_DUST, _DUST_STORM = "eridium_dust:3 western:2 copper_sky:2 radioactive", "mars_storm:3 wall_of_dust:2 black_blizzard:2 ember_storm:2 dirty_thunder:2"
_COLD = "diamond_dust:3 thin_air:2 watercolour:2 blue_hour blue_giant ice_moon:2 aurora:2 river_of_stars:2"
_OWN = {"light_snow": _SNOW, "snow": _SNOW, "sleet": _SNOW, "heavy_snow": _BLIZZARD, "light_dust": _DUST, "dust": _DUST, "heavy_dust": _DUST_STORM,
        "pollen": "dandelions:3 cherry_blossoms:2 indian_summer:2 mint_morning:2 honey_light:2 glow_worms:3",
        # a cold and clear day, a grey one, an old photograph
        "crystal_air": _COLD, "nordic_light": _COLD, "overcast": "cloud_ceiling:4 cathedral_light:2 pale_sun:2 low_mist silver_shafts:3 held_breath",
        "faded_photo": "sepia:3 watercolour:2 ink_painting:2 silent_film dream_sequence"}
_OF_CLIMATE = {("fall", "snow"): _SNOW, ("storm", "snow"): _BLIZZARD, ("fall", "desert"): _DUST, ("fall", "crater"): _DUST, ("storm", "desert"): _DUST_STORM,
               ("storm", "crater"): _DUST_STORM}
_KINDS = {"calm": "calm", "haze": "calm", "fog": "fog", "fall1": "fall", "fall2": "fall", "fall3": "storm", "wild": "storm"}
_SKIES_OF_THE_STORY = ("prison_intro", "return_from_elpis", "grasslands_start")                      # no region has them today
_GRIM = ("Global_BLOODRAIN", "Global_Spooky")     # nature is not haunted

COMBOS = tuple(look for look in LOOKS.values() if look.base)
_FALLING = {"snow": ("Snow",), "dust": ("Dust", "Crater"), "rain": ("Rain", "RAIN")}


def _weighed(text: str) -> list[tuple[str, float]]:
    return [(look, float(weight or 1)) for look, _, weight in (part.partition(":") for part in text.split())]


def kind_of(name: str) -> str:
    return "calm" if name == QUIET else _KINDS[name if name in MOODS else LOOKS[name].mood]


def _falls(layer: str) -> str:
    """What comes down in a weather of the open world."""
    return next((what for what, words in _FALLING.items() if any(word in layer for word in words)), "")


def best(name: str) -> str:
    """The part of the day in which this weather is worth a look; empty when it always is."""
    return next((part for part, names in _BY.items() if name in names), "")


def _seen(name: str, place: Place) -> str:
    shown = resolve(name, *place)
    return shown.look if shown is not None and shown.look else name


def ordinary(name: str, place: Place, when: str) -> bool:
    """Whether one would see an everyday weather, or nothing worth a look at this time of day."""
    shown = resolve(name, *place)
    if shown is None:
        return True
    look = LOOKS.get(shown.look)
    if look is not None and look.base:            # a combination is a wonder by its sky: not where that sky is at home
        return shown.layer in EVERYDAY and look.base.casefold() not in _SKIES_OF_THE_STORY and _BASES[look.base.casefold()] == place.climate
    return shown.layer in EVERYDAY or when != DAY and shown.look in _BY[DAY] or when != NIGHT and shown.look in _BY[NIGHT]


def _choices(name: str, theme: str, place: Place, hour: float, gentle: bool) -> list[tuple[str, float]]:
    kind = kind_of(name)
    if name == QUIET and place.file:
        return _weighed(_QUIET[theme])
    if not place.file:                            # a storm stays wet, and the first snow white: only the sky above it is another one
        here = resolve(name, *place) if name != QUIET else None
        layer = here.layer if here is not None else ""                       # what the world logic has made of it: a neon rain is a clear evening here
        falls = _falls(layer)
        kind = ("storm" if kind == "storm" else "fall") if falls else "fog" if "Fog" in layer else "calm"
        return [(look.name, 1.0) for look in COMBOS if kind_of(look.name) == kind and _falls(look.layer) == falls and not (theme == "nature" and look.layer in _GRIM)
                and (look.hour is None or abs((look.hour - hour + 12.0) % 24.0 - 12.0) <= NEAR)]
    table = {"calm": _GENTLE if gentle else _BOLD, "fog": _FOG, "fall": _FALL, "storm": _STORM}[kind]
    text = _OWN.get(name) or f"{table[theme]} {_OF_CLIMATE.get((kind, place.climate), '')}"
    if kind == "calm" and gentle and name not in _OWN:
        text += " " + _QUIET[theme]
    return _weighed(text)


def special(name: str, theme: str, place: Place, when: str, hour: float, rng: random.Random, gentle: bool = True, avoid: Collection[str] = ()) -> str:
    """What to show for this look or mood. Itself when it is no everyday weather, or when this place has nothing better. In both cases by the
    name of what one sees here: the world logic makes a purple rain of eridium dust where it rains.

    ``avoid``: the weathers that were there last; a new one shall look new. ``name`` may also be "quiet": a sky for a quiet stretch."""
    if name != QUIET and not ordinary(name, place, when):
        return _seen(name, place)
    found = [(_seen(look, place), weight) for look, weight in _choices(name, theme, place, hour, gentle) if not ordinary(look, place, when)]
    found = [one for one in found if one[0] not in avoid] or [one for one in found if one[0] not in [*avoid][:1]] or found
    return rng.choices([look for look, _w in found], [weight for _l, weight in found])[0] if found else name
