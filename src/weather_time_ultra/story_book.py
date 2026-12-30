"""The stories. Moods (calm, haze, fog, fall1, fall2, fall3, wild) become the weather of the place where they are told: rain in
the Fadefields, snow in the Terminus Range, dust in the Carcadia Burn. Names of looks are in catalog.py."""

from __future__ import annotations

from . import book_cosmic, book_dread, book_madness, book_nature
from .catalog import LOOKS
from .stories import Story


# Looks that can stand in for each other without breaking the mood.
RELATIVES: dict[str, tuple[str, ...]] = {
    "calm": ("haze", "golden_hour", "clear"), "haze": ("calm", "golden_hour", "pastel_dream", "fall1"), "fog": ("silent_ash", "haze", "fall1"),
    "fall1": ("haze", "fall2", "fog"), "fall2": ("fall1", "fall3"), "fall3": ("fall2", "thunder_fury", "wild"),
    "pollen": ("pastel_dream", "golden_hour"), "golden_hour": ("haze", "calm", "pastel_dream"), "pastel_dream": ("golden_hour", "haze"),
    "light_snow": ("snow", "calm", "fog"), "snow": ("light_snow", "heavy_snow"), "heavy_snow": ("snow", "whiteout"), "whiteout": ("heavy_snow", "silent_ash"),
    "light_dust": ("haze", "dust"), "dust": ("light_dust", "heavy_dust"), "heavy_dust": ("dust", "ember_storm"), "ember_storm": ("heavy_dust", "volcanic_ash"),
    "volcanic_ash": ("silent_ash", "ember_storm"), "silent_ash": ("fog", "volcanic_ash"), "dry_lightning": ("fall3", "calm", "thunder_fury"),
    "thunder_fury": ("fall3", "monsoon", "dry_lightning"), "monsoon": ("thunder_fury", "fall3"), "spooky": ("fog", "blood_rain", "silent_ash"),
    "blood_rain": ("black_rain", "spooky"), "black_rain": ("blood_rain", "fall3"), "blood_moon": ("star_ocean", "spooky", "elpis_glow"),
    "star_ocean": ("aurora", "blue_hour", "elpis_glow"), "aurora": ("star_ocean", "vaporwave", "elpis_glow"), "elpis_glow": ("star_ocean", "blue_hour"),
    "blue_hour": ("star_ocean", "calm", "aurora"), "eclipse": ("blue_hour", "star_ocean"), "vaporwave": ("phase_storm", "aurora", "candy_rain"),
    "phase_storm": ("vaporwave", "dry_lightning"), "golden_rain": ("golden_hour", "candy_rain"), "candy_rain": ("pastel_dream", "golden_rain", "vaporwave"),
    "acid_storm": ("poison", "thunder_fury", "vaporwave"), "poison": ("acid_storm", "fog"), "noir": ("black_rain", "fog"),
    "sleet": ("fall2", "snow"), "mud_rain": ("dust", "fall2"), "ice_storm": ("whiteout", "thundersnow"), "thundersnow": ("ice_storm", "heavy_snow"),
    "cloudburst": ("fall3", "monsoon"), "warm_downpour": ("fall2", "golden_rain"), "hurricane": ("monsoon", "cloudburst"),
    "wall_of_dust": ("heavy_dust", "black_blizzard"), "black_blizzard": ("wall_of_dust", "soot_fall"), "mars_storm": ("orange_world", "heavy_dust"),
    "dirty_thunder": ("ember_storm", "dry_lightning"), "rain_of_fire": ("ember_storm", "red_giant"), "spark_storm": ("dry_lightning", "phase_storm"),
    "charged_fog": ("fog", "dry_lightning"), "soot_fall": ("silent_ash", "volcanic_ash"), "april_squall": ("fall1", "golden_rain"),
    "crimson_aurora": ("aurora", "blood_moon"), "violet_aurora": ("aurora", "nebula"), "solar_storm": ("aurora", "spark_storm"),
    "polar_night": ("deep_space", "blue_hour"), "midnight_sun": ("harvest_moon", "bright_night"), "harvest_moon": ("golden_hour", "midnight_sun"),
    "ice_moon": ("elpis_glow", "moonlit_snow"), "jade_moon": ("aurora", "elpis_glow"), "new_moon": ("star_ocean", "deep_space"),
    "stardust": ("star_ocean", "golden_glitter"), "nebula": ("violet_aurora", "ultraviolet"), "deep_space": ("star_ocean", "polar_night"),
    "red_giant": ("orange_world", "copper_sky"), "blue_giant": ("blue_hour", "nordic_light"), "ring_of_fire": ("eclipse", "red_giant"),
    "comet_night": ("stardust", "star_ocean"), "siren_sky": ("phase_storm", "violet_aurora"), "vault_light": ("golden_hour", "nebula"),
    "cherry_blossoms": ("pastel_dream", "pollen"), "turquoise_snow": ("snow", "ice_moon"), "golden_glitter": ("golden_rain", "stardust"),
    "confetti": ("candy_rain", "golden_glitter"), "ink_sky": ("new_moon", "overcast"), "toxic_spores": ("poison", "radioactive"),
    "purple_rain": ("neon_rain", "slag_storm"), "emerald_rain": ("acid_storm", "purple_rain"), "milk_fog": ("fog", "low_mist"),
    "orange_world": ("copper_sky", "red_giant"), "mint_morning": ("low_mist", "pastel_dream"), "bubblegum_fog": ("pastel_dream", "candy_rain"),
    "radioactive": ("toxic_spores", "acid_storm"), "ultraviolet": ("nebula", "vaporwave"), "copper_sky": ("orange_world", "haze"),
    "slag_storm": ("purple_rain", "phase_storm"), "eridium_dust": ("ultraviolet", "purple_rain"), "red_snow": ("blood_rain", "snow"),
    "sepia": ("faded_photo", "golden_hour"), "silent_film": ("noir", "sepia"), "western": ("copper_sky", "light_dust"),
    "horror_night": ("fog", "spooky"), "underwater": ("blue_hour", "ink_sky"), "indian_summer": ("golden_hour", "pollen"),
    "frosty_morning": ("light_snow", "nordic_light"), "low_mist": ("fog", "mint_morning"), "cathedral_light": ("golden_hour", "haze"),
    "neon_rain": ("vaporwave", "purple_rain"), "faded_photo": ("sepia", "overcast"), "hard_light": ("crystal_air", "calm"),
    "heat_wave": ("copper_sky", "haze"), "overcast": ("haze", "fall1"), "moonlit_snow": ("light_snow", "ice_moon"),
    "front_line": ("soot_fall", "dirty_thunder"), "dream_sequence": ("pastel_dream", "milk_fog"), "nordic_light": ("crystal_air", "frosty_morning"),
}
# What a detour between two beats looks like.
PALETTES = {
    "nature": "calm:3 haze:3 fall1:3 fall2 fog golden_hour:2 pollen dry_lightning low_mist overcast:2 crystal_air cathedral_light april_squall",
    "dread": "fog:4 silent_ash:2 dry_lightning:2 spooky black_rain fall1 calm charged_fog overcast:2 horror_night soot_fall ink_sky",
    "cosmic": "star_ocean:3 blue_hour:2 aurora vaporwave elpis_glow:2 phase_storm calm:2 stardust violet_aurora nebula siren_sky new_moon",
    "madness": "candy_rain golden_rain vaporwave noir acid_storm fall3 pastel_dream aurora heavy_dust snow confetti bubblegum_fog hard_light "
               "orange_world slag_storm silent_film underwater",
}

# After these a calm weather follows; and those are worth a longer look.
STRONG = frozenset({"fall3", "wild", *(look.name for look in LOOKS.values() if look.mood in ("fall3", "wild"))})
MILD = frozenset({"calm", "haze", "fog", *(look.name for look in LOOKS.values() if look.mood in ("calm", "haze", "fog"))})
RARE = frozenset(look.name for look in LOOKS.values() if look.group in ("storm", "sky", "colour", "combo"))

BOOK: dict[str, Story] = {story.name: story for story in (*book_nature.STORIES, *book_dread.STORIES, *book_cosmic.STORIES, *book_madness.STORIES)}
