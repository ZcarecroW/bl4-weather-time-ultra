"""Ready-made things for people who do not want to turn every screw: loops of the clock and mixes of the lottery."""

from __future__ import annotations

from .catalog import LOOKS
from .lottery import DEFAULT

# from, to (hours), speed: 1 = as fast as the game's own day
LOOPS: dict[str, tuple[float, float, float]] = {
    "sunset": (18.5, 20.0, 0.5), "sunrise": (5.0, 7.0, 0.5), "golden": (17.5, 19.5, 0.5),
    "day": (8.0, 17.0, 1.0), "night": (21.0, 4.0, 1.0), "blue": (20.0, 21.5, 0.25),
    "evening": (16.0, 23.0, 4.0), "quick": (0.0, 23.5, 15.0), "witching": (2.0, 4.0, 0.25),
}


def _tickets(text: str) -> dict[str, int]:
    """"clear:5 rain" -> {"clear": 5, "rain": 1}"""
    found = {}
    for part in text.split():
        name, _, count = part.partition(":")
        found[name] = int(count or 1)
    return found


MIXES: dict[str, dict[str, int]] = {
    "everyday": DEFAULT,
    "calm_sky": _tickets("clear:6 crystal_air:3 golden_hour:3 pollen:3 indian_summer:2 nordic_light:2 pastel_dream cathedral_light:2 overcast "
                         "cherry_blossoms mint_morning star_ocean faded_photo"),
    "rain_lover": _tickets("light_rain:5 rain:6 heavy_rain:4 april_squall:3 cloudburst:2 warm_downpour:2 monsoon:2 thunder_fury:2 neon_rain "
                           "purple_rain emerald_rain golden_rain overcast:3 low_mist:2 foggy:2"),
    "winter": _tickets("light_snow:6 snow:6 heavy_snow:3 frosty_morning:4 nordic_light:3 moonlit_snow:3 sleet:2 whiteout ice_storm "
                       "thundersnow ice_moon:2 polar_night crystal_air:2"),
    "desert_life": _tickets("clear:3 heat_wave:4 western:4 light_dust:5 dust:4 heavy_dust:3 copper_sky:3 wall_of_dust:2 dirty_thunder "
                            "mars_storm black_blizzard dry_lightning:2 orange_world"),
    "storm_chaser": _tickets("thunder_fury:3 hurricane:3 monsoon:2 cloudburst:3 heavy_rain:3 heavy_snow:2 whiteout:2 ice_storm:2 thundersnow:2 "
                             "heavy_dust:2 wall_of_dust:2 black_blizzard:2 dirty_thunder:2 ember_storm:2 spark_storm dry_lightning:2"),
    "magic_nights": _tickets("aurora:3 crimson_aurora:3 violet_aurora:3 star_ocean:3 stardust:2 nebula:2 elpis_glow:2 harvest_moon:2 ice_moon:2 "
                             "jade_moon:2 blood_moon siren_sky:2 comet_night:2 solar_storm vault_light midnight_sun"),
    "crazy_colours": {name: 1 for name, look in LOOKS.items() if look.group == "colour"},
    "cinema": {name: 1 for name, look in LOOKS.items() if look.group == "film"},
    "haunted": _tickets("spooky:4 foggy:3 silent_ash:3 blood_rain:3 horror_night:4 black_rain:2 charged_fog:2 soot_fall:2 ink_sky new_moon:2 "
                        "blood_moon:2 ghost_hour ghost_crater cell_block_ghosts red_snow"),
    "quiet": {name: 1 for name, look in LOOKS.items() if look.group == "quiet"},
    "everything": {name: 1 for name in LOOKS},
    "nothing": {},
}


def mix_of(tickets: dict[str, int]) -> str:
    """The mix these tickets come from; empty when somebody handed them out himself."""
    return next((name for name, mix in MIXES.items() if mix == tickets), "")
