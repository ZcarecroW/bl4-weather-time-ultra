"""Every weather the mod offers, and which of the game's sky layers it is in which part of the world.

Three kinds, and the window says which is which:
- vanilla and combo: every player sees them, only the host has the mod;
- new: drawn by the optional weather file. A player without it sees the closest vanilla weather instead.

Names of layers and skies: NCS table ``timeofdaycycle``, build 26007962.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

from .likeness import LIKENESS

# --- skies (NCS record -> layers it has). A layer a sky does not know is ignored by the game. ----------------------------------
WORLD = "tod_world_p"
SKIES: dict[str, frozenset[str]] = {name: frozenset(layers.split()) for name, layers in {
    WORLD: "G_Clear G_Pollen_Light G_Rain_Heavy G_Rain_Medium G_Rain_Light G_Foggy M_Clear M_Snow_Heavy M_Snow_Medium M_Snow_Light "
           "S_Clear S_Dust_Heavy S_Dust_Medium S_Dust_Light S_Foggy S_Poison S_Crater Global_BLOODRAIN Global_Snow Global_Dust "
           "Global_Spooky",
    "tod_cowbell_p": "M_Clear V_Snow_Blizzard V_Snow_Heavy V_Snow_Medium V_Snow_Light",
    "tod_harmonica": "Skip Monsoon Volcano",
    "tod_banjo": "DisableWeather B_Snow",
    "tod_harp_p": "H_Clear Harp_Dust_Heavy",
    "tod_city": "Skip Global_Dust Global_BLOODRAIN Global_Snow",
    "tod_intro_p": "G_Clear G_Rain_Heavy G_Rain_Medium G_Rain_Light G_Foggy M_Clear M_Snow_Heavy M_Snow_Medium M_Snow_Light S_Clear "
                   "S_Dust_Heavy S_Dust_Medium S_Dust_Light S_Foggy S_Poison",
    "tod_cello_p": "", "tod_mandolin_p": "", "tod_tuba": "", "tod_raid1_p": "", "tod_raid2": "", "tod_viola_p": "",
}.items()}
PACKED = frozenset(SKIES) - {"tod_intro_p"}       # skies the weather file adds to (no level uses the other one)
DAY_SECONDS = {"tod_harmonica": 5730.0, "tod_city": 6740.0, "tod_intro_p": 6740.0}
DEFAULT_BASE = {WORLD: "Grasslands_Default_Cycle", "tod_intro_p": "Grasslands_Default_Cycle", "tod_cowbell_p": "VotD_Default_Cycle", "tod_banjo": "Banjo_Default_Cycle_Snow",
                "tod_harp_p": "Harp_Default_Cycle", "tod_harmonica": "Harmonica_Solstice", "tod_city": "City_Default_New EV",
                "tod_cello_p": "Cello_Default_Cycle", "tod_mandolin_p": "Mandolin_Default_Cycle", "tod_tuba": "Tuba_Default_Cycle",
                "tod_raid1_p": "Raid1_Default_Cycle", "tod_raid2": "Raid2_Default_Cycle_Base", "tod_viola_p": "Viola_Cove_Sunrise"}

# --- climates: what the sky of a region does by nature ------------------------------------------------------------------------------
GRASS, SNOW, DESERT, CRATER, TROPIC, BARE, HALL = "grass", "snow", "desert", "crater", "tropic", "bare", "hall"
_BASES = {"grasslands_default_cycle": GRASS, "grasslands_start": GRASS, "prison_intro": GRASS, "return_from_elpis": GRASS,
          "mountains_default_cycle": SNOW, "mountains_fortress_default_cycle": SNOW, "shattered_lands_default_cycle": DESERT,
          "shattered_lands_crater_default_cycle": CRATER}
WORLD_BASES = frozenset(_BASES)
_SKY_CLIMATE = {"tod_cowbell_p": SNOW, "tod_banjo": SNOW, "tod_harp_p": DESERT, "tod_harmonica": TROPIC, "tod_viola_p": GRASS}
# Rooms: houses without snow, vaults, a club, a dungeon. All other base skies of all 23,502 levels are under the open sky, or no sky of ours.
HALLS = frozenset({"banjo_default_cycle_nosnow", "votd_vault", "cos_default_cycle", "viola_elpis_dungeon", "viola_phase"})
# The forecast of this map names the weathers of the grasslands, but its sky has none of them: the weather file brings them.
FORECAST_ONLY = frozenset({"tod_viola_p"})
OPEN_CLIMATES = (GRASS, SNOW, DESERT, CRATER)     # regions of the open world the player can set one by one

# natural strength ladder per sky and climate: calm, haze, fog, fall1..fall3, wild
MOODS = ("calm", "haze", "fog", "fall1", "fall2", "fall3", "wild")
_NATURE: dict[tuple[str, str], tuple[str, ...]] = {
    (WORLD, GRASS): ("G_Clear", "G_Pollen_Light", "G_Foggy", "G_Rain_Light", "G_Rain_Medium", "G_Rain_Heavy", "G_Rain_Heavy"),
    (WORLD, SNOW): ("M_Clear", "M_Snow_Light", "M_Snow_Light", "M_Snow_Light", "M_Snow_Medium", "M_Snow_Heavy", "M_Snow_Heavy"),
    (WORLD, DESERT): ("S_Clear", "S_Dust_Light", "S_Foggy", "S_Dust_Light", "S_Dust_Medium", "S_Dust_Heavy", "S_Poison"),
    (WORLD, CRATER): ("S_Clear", "S_Dust_Light", "S_Foggy", "S_Dust_Medium", "S_Dust_Heavy", "S_Crater", "S_Crater"),
    ("tod_intro_p", GRASS): ("G_Clear", "G_Clear", "G_Foggy", "G_Rain_Light", "G_Rain_Medium", "G_Rain_Heavy", "G_Rain_Heavy"),
    ("tod_intro_p", SNOW): ("M_Clear", "M_Snow_Light", "M_Snow_Light", "M_Snow_Light", "M_Snow_Medium", "M_Snow_Heavy", "M_Snow_Heavy"),
    ("tod_intro_p", DESERT): ("S_Clear", "S_Dust_Light", "S_Foggy", "S_Dust_Light", "S_Dust_Medium", "S_Dust_Heavy", "S_Poison"),
    ("tod_cowbell_p", SNOW): ("M_Clear", "V_Snow_Light", "V_Snow_Light", "V_Snow_Light", "V_Snow_Medium", "V_Snow_Heavy", "V_Snow_Blizzard"),
    ("tod_banjo", SNOW): ("DisableWeather", "DisableWeather", "B_Snow", "B_Snow", "B_Snow", "B_Snow", "B_Snow"),
    ("tod_harp_p", DESERT): ("H_Clear", "H_Clear", "Harp_Dust_Heavy", "Harp_Dust_Heavy", "Harp_Dust_Heavy", "Harp_Dust_Heavy", "Harp_Dust_Heavy"),
    ("tod_harmonica", TROPIC): ("Skip", "Skip", "Monsoon", "Monsoon", "Monsoon", "Monsoon", "Volcano"),
}
# the weather file's own version of the usual weathers, for skies that lack them
_CLASSIC = {"calm": "WTU_Clear", "haze": "WTU_Pollen", "fog": "WTU_Fog", "fall1": "WTU_Drizzle", "fall2": "WTU_Rain",
            "fall3": "WTU_Downpour", "wild": "WTU_Downpour"}
RESET_LAYER = "WTU_Neutral"


def climate_of(sky: str, base: str) -> str:
    if base.casefold() in HALLS:
        return HALL
    return _BASES.get(base.casefold(), GRASS) if sky in (WORLD, "tod_intro_p") else _SKY_CLIMATE.get(sky, BARE)


def natural(sky: str, climate: str, mood: str) -> str | None:
    ladder = _NATURE.get((sky, climate))
    return ladder[MOODS.index(mood)] if ladder else None


@dataclass(frozen=True)
class Look:
    """One weather. ``mood`` is its place on the natural ladder; ``home`` the climates where it belongs (empty = everywhere)."""
    name: str
    group: str                                    # vanilla, dlc, combo, storm, sky, colour, film, quiet
    mood: str
    layer: str = ""                               # vanilla layer, or WTU_ layer
    home: frozenset[str] = frozenset()
    twins: dict[str, str] = field(default_factory=dict)      # climate -> layer that looks right there, for "any weather anywhere"
    classic: str = ""                             # layer of the weather file for skies without this weather
    instead: dict[str, str] = field(default_factory=dict)    # climate -> other look, when the world logic is on
    base: str = ""                                # combo: base sky of the open world
    hour: float | None = None                     # combo: time of day that belongs to it

    @property
    def needs_file(self) -> bool:
        return self.layer.startswith("WTU_")


def _v(name: str, mood: str, layer: str, home: str, classic: str, **twins: str) -> Look:
    return Look(name, "vanilla", mood, layer, frozenset(home.split()), twins, classic)


_VANILLA = (
    _v("clear", "calm", "G_Clear", "", "WTU_Clear", snow="M_Clear", desert="S_Clear", crater="S_Clear"),
    _v("pollen", "haze", "G_Pollen_Light", GRASS, "WTU_Pollen"),
    _v("foggy", "fog", "G_Foggy", f"{GRASS} {DESERT} {CRATER}", "WTU_Fog", desert="S_Foggy", crater="S_Foggy"),
    _v("light_rain", "fall1", "G_Rain_Light", f"{GRASS} {TROPIC}", "WTU_Drizzle"),
    _v("rain", "fall2", "G_Rain_Medium", f"{GRASS} {TROPIC}", "WTU_Rain"),
    _v("heavy_rain", "fall3", "G_Rain_Heavy", f"{GRASS} {TROPIC}", "WTU_Downpour"),
    _v("light_snow", "fall1", "M_Snow_Light", SNOW, "WTU_Snow"),
    _v("snow", "fall2", "M_Snow_Medium", SNOW, "WTU_Snow", grass="Global_Snow", desert="Global_Snow", crater="Global_Snow"),
    _v("heavy_snow", "fall3", "M_Snow_Heavy", SNOW, "WTU_Snowstorm", grass="Global_Snow", desert="Global_Snow", crater="Global_Snow"),
    _v("light_dust", "fall1", "S_Dust_Light", f"{DESERT} {CRATER}", "WTU_Dust"),
    _v("dust", "fall2", "S_Dust_Medium", f"{DESERT} {CRATER}", "WTU_Dust"),
    _v("heavy_dust", "fall3", "S_Dust_Heavy", f"{DESERT} {CRATER}", "WTU_Sandstorm", snow="Global_Dust"),
    _v("poison", "wild", "S_Poison", f"{DESERT} {CRATER}", "WTU_AcidStorm"),
    _v("crater", "wild", "S_Crater", CRATER, "WTU_Sandstorm"),
    _v("blood_rain", "fall3", "Global_BLOODRAIN", "", "WTU_BlackRain"),
    _v("spooky", "wild", "Global_Spooky", "", "WTU_SilentAsh"),
)
_DLC = (
    Look("blizzard", "dlc", "wild", "V_Snow_Blizzard", frozenset({SNOW}), classic="WTU_Whiteout"),
    Look("monsoon_dlc", "dlc", "fall3", "Monsoon", frozenset({TROPIC}), classic="WTU_Monsoon"),
    Look("volcano", "dlc", "wild", "Volcano", frozenset({TROPIC}), classic="WTU_VolcanicAsh"),
    Look("harp_dust", "dlc", "fall3", "Harp_Dust_Heavy", frozenset({DESERT}), classic="WTU_Sandstorm"),
)


def _c(name: str, mood: str, layer: str, base: str, hour: float | None = None) -> Look:
    return Look(name, "combo", mood, layer, base=base, hour=hour)


_GRASSLAND, _RANGE, _FORTRESS = "Grasslands_Default_Cycle", "Mountains_Default_Cycle", "Mountains_Fortress_Default_Cycle"
_BURN, _RIM = "Shattered_Lands_Default_Cycle", "Shattered_Lands_Crater_Default_Cycle"
_PRISON, _HOME, _FIRST = "Prison_Intro", "Return_From_Elpis", "Grasslands_Start"      # skies of the story: the prison, the way back from the moon, day one
_COMBOS = (
    _c("crater_inferno", "wild", "S_Crater", _RIM), _c("nuclear_winter", "fall3", "Global_Snow", _RIM),
    _c("red_night", "fall3", "Global_BLOODRAIN", _BURN, 0.0), _c("ghost_hour", "wild", "Global_Spooky", _RANGE, 3.0),
    _c("frozen_desert", "fall3", "Global_Snow", _BURN), _c("desert_rain", "fall3", "G_Rain_Heavy", _BURN),
    _c("poison_dawn", "wild", "S_Poison", _GRASSLAND, 5.6), _c("prison_mist", "fog", "G_Foggy", "Prison_Intro"),
    _c("homecoming", "calm", "G_Clear", "Return_From_Elpis"), _c("alpine_bloom", "haze", "G_Pollen_Light", _RANGE, 19.0),
    _c("rust_storm", "fall3", "Global_Dust", _GRASSLAND, 19.0), _c("silver_night", "fall1", "M_Snow_Light", _GRASSLAND, 0.0),
    _c("storm_over_ice", "fall3", "G_Rain_Heavy", _RANGE), _c("burning_evening", "calm", "S_Clear", _RIM, 19.6),
    # red
    _c("crimson_dawn", "fall3", "Global_BLOODRAIN", _GRASSLAND, 5.6), _c("crimson_peaks", "fall3", "Global_BLOODRAIN", _RANGE, 17.0),
    _c("blood_noon", "fall3", "Global_BLOODRAIN", _RIM, 12.0), _c("last_walk", "fall3", "Global_BLOODRAIN", _PRISON),
    # haunted
    _c("haunted_meadow", "wild", "Global_Spooky", _GRASSLAND, 22.0), _c("haunted_dunes", "wild", "Global_Spooky", _BURN, 2.0),
    _c("ghost_fortress", "wild", "Global_Spooky", _FORTRESS, 1.0), _c("ghost_crater", "wild", "Global_Spooky", _RIM, 23.0),
    _c("cell_block_ghosts", "wild", "Global_Spooky", _PRISON),
    # white
    _c("snow_in_summer", "fall2", "Global_Snow", _GRASSLAND, 12.0), _c("snow_at_sunset", "fall2", "Global_Snow", _GRASSLAND, 19.6),
    _c("midnight_snow", "fall2", "Global_Snow", _HOME, 0.0), _c("fortress_winter", "fall2", "Global_Snow", _FORTRESS, 9.0),
    _c("prison_winter", "fall2", "Global_Snow", _PRISON), _c("snow_on_embers", "fall2", "Global_Snow", _RIM, 5.8),
    _c("desert_frost", "fall2", "Global_Snow", _BURN, 1.0),
    # dust
    _c("noon_dust", "fall3", "Global_Dust", _BURN, 13.0), _c("dust_over_ice", "fall3", "Global_Dust", _RANGE, 15.0),
    _c("rusty_fortress", "fall3", "Global_Dust", _FORTRESS, 18.0), _c("smouldering_night", "fall3", "Global_Dust", _RIM, 23.5),
    _c("dust_of_years", "fall2", "Global_Dust", _PRISON), _c("moon_dust", "fall2", "Global_Dust", _HOME, 20.0),
    # fog
    _c("fog_of_day_one", "fog", "G_Foggy", _FIRST, 7.0), _c("fog_over_dunes", "fog", "S_Foggy", _BURN, 6.0),
    _c("fog_on_the_peaks", "fog", "G_Foggy", _RANGE, 8.0), _c("burning_fog", "fog", "S_Foggy", _RIM, 19.0),
    _c("midnight_fog", "fog", "G_Foggy", _GRASSLAND, 0.0), _c("fortress_in_fog", "fog", "G_Foggy", _FORTRESS, 4.0),
    _c("moon_fog", "fog", "G_Foggy", _HOME, 22.0),
    # pollen
    _c("blooming_desert", "haze", "G_Pollen_Light", _BURN, 10.0), _c("fireflies", "haze", "G_Pollen_Light", _GRASSLAND, 23.0),
    _c("moon_blossoms", "haze", "G_Pollen_Light", _HOME, 21.0), _c("flowers_on_the_rim", "haze", "G_Pollen_Light", _RIM, 17.0),
    # clear
    _c("first_morning", "calm", "G_Clear", _FIRST, 8.0), _c("stars_over_fortress", "calm", "M_Clear", _FORTRESS, 0.0),
    _c("alpine_morning", "calm", "M_Clear", _RANGE, 7.0), _c("alpenglow", "calm", "M_Clear", _RANGE, 19.8),
    _c("high_noon", "calm", "S_Clear", _BURN, 12.0), _c("desert_night", "calm", "S_Clear", _BURN, 0.0),
    _c("crater_dawn", "calm", "S_Clear", _RIM, 5.7), _c("yard_time", "calm", "G_Clear", _PRISON), _c("moonrise", "calm", "G_Clear", _HOME, 21.0),
    # poison and rain
    _c("toxic_noon", "wild", "S_Poison", _RIM, 14.0), _c("toxic_moon", "wild", "S_Poison", _HOME, 23.0),
    _c("grey_drizzle", "fall1", "G_Rain_Light", _PRISON), _c("rain_on_day_one", "fall2", "G_Rain_Medium", _FIRST, 10.0),
)


def _n(name: str, group: str, mood: str, layer: str, home: str = "", **instead: str) -> Look:
    return Look(name, group, mood, "WTU_" + layer, frozenset(home.split()), instead=instead)


def _more(group: str, text: str) -> tuple[Look, ...]:
    """One weather per line: name, mood, where it belongs ("-" = everywhere), what it is elsewhere ("snow=whiteout")."""
    found = []
    for line in text.strip().splitlines():
        name, mood, home, *elsewhere = line.split()
        layer = "".join(part.capitalize() for part in name.split("_"))
        found.append(_n(name, group, mood, layer, "" if home == "-" else home.replace(",", " "), **dict(pair.split("=") for pair in elsewhere)))
    return tuple(found)


_NEW = (
    _n("thunder_fury", "storm", "fall3", "ThunderFury", f"{GRASS} {TROPIC} {BARE}", snow="whiteout", desert="ember_storm", crater="ember_storm"),
    _n("dry_lightning", "storm", "haze", "DryLightning"),
    _n("whiteout", "storm", "wild", "Whiteout", f"{SNOW} {BARE}", grass="thunder_fury", tropic="monsoon", desert="ember_storm", crater="ember_storm"),
    _n("monsoon", "storm", "fall3", "Monsoon", f"{GRASS} {TROPIC} {BARE}", snow="whiteout", desert="ember_storm", crater="ember_storm"),
    _n("ember_storm", "storm", "fall3", "EmberStorm", f"{DESERT} {CRATER} {BARE}", grass="dry_lightning", snow="whiteout", tropic="volcanic_ash"),
    _n("volcanic_ash", "storm", "fall2", "VolcanicAsh", f"{DESERT} {CRATER} {TROPIC} {BARE}", grass="dry_lightning", snow="silent_ash"),
    _n("aurora", "sky", "calm", "Aurora"), _n("star_ocean", "sky", "calm", "StarOcean"), _n("blood_moon", "sky", "calm", "BloodMoon"),
    _n("elpis_glow", "sky", "calm", "ElpisGlow"), _n("eclipse", "sky", "calm", "Eclipse"), _n("phase_storm", "sky", "fall2", "PhaseStorm"),
    _n("golden_rain", "colour", "fall1", "GoldenRain"), _n("acid_storm", "colour", "fall3", "AcidStorm"),
    _n("candy_rain", "colour", "fall1", "CandyRain"), _n("vaporwave", "colour", "calm", "Vaporwave"),
    _n("black_rain", "colour", "fall3", "BlackRain"),
    _n("golden_hour", "film", "haze", "GoldenHour"), _n("noir", "film", "fall2", "Noir"), _n("silent_ash", "film", "fog", "SilentAsh"),
    _n("pastel_dream", "film", "haze", "PastelDream"), _n("blue_hour", "film", "calm", "BlueHour"),
    _n("crystal_air", "film", "calm", "CrystalAir"), _n("bright_night", "film", "calm", "BrightNight"),
    *_more("storm", """
        sleet fall2 snow,bare grass=heavy_rain tropic=heavy_rain desert=dust crater=dust
        mud_rain fall2 grass,desert,crater,tropic,bare snow=sleet
        ice_storm fall3 snow,bare grass=thunder_fury tropic=hurricane desert=wall_of_dust crater=wall_of_dust
        thundersnow fall3 snow,bare grass=thunder_fury tropic=monsoon desert=dirty_thunder crater=dirty_thunder
        cloudburst fall3 grass,tropic,bare snow=thundersnow desert=wall_of_dust crater=wall_of_dust
        warm_downpour fall3 grass,tropic,bare snow=heavy_snow desert=mud_rain crater=mud_rain
        hurricane fall3 grass,tropic,bare snow=whiteout desert=black_blizzard crater=black_blizzard
        wall_of_dust fall3 desert,crater,bare grass=cloudburst snow=whiteout tropic=hurricane
        black_blizzard fall3 desert,crater,bare grass=hurricane snow=soot_fall tropic=volcanic_ash
        mars_storm fall3 desert,crater,bare grass=april_squall snow=ice_storm tropic=warm_downpour
        dirty_thunder fall3 desert,crater,bare grass=thunder_fury snow=thundersnow tropic=monsoon
        rain_of_fire wild desert,crater,tropic,bare grass=dry_lightning snow=spark_storm
        spark_storm fall3 -
        charged_fog fog -
        soot_fall fall2 -
        april_squall fall2 grass,tropic,bare snow=light_snow desert=light_dust crater=light_dust
    """),
    *_more("sky", """
        crimson_aurora calm -
        violet_aurora calm -
        solar_storm calm -
        polar_night calm -
        midnight_sun calm -
        harvest_moon calm -
        ice_moon calm -
        jade_moon calm -
        new_moon calm -
        stardust calm -
        nebula calm -
        deep_space calm -
        red_giant calm -
        blue_giant calm -
        ring_of_fire calm -
        comet_night calm -
        siren_sky calm -
        vault_light calm -
    """),
    *_more("colour", """
        cherry_blossoms haze -
        turquoise_snow fall2 snow,bare grass=emerald_rain tropic=emerald_rain desert=eridium_dust crater=eridium_dust
        golden_glitter fall1 -
        confetti fall1 -
        ink_sky calm -
        toxic_spores haze -
        purple_rain fall2 grass,tropic,bare snow=turquoise_snow desert=eridium_dust crater=eridium_dust
        emerald_rain fall2 grass,tropic,bare snow=turquoise_snow desert=radioactive crater=radioactive
        milk_fog fog -
        orange_world calm -
        mint_morning haze -
        bubblegum_fog fog -
        radioactive fall1 desert,crater,bare grass=toxic_spores snow=mint_morning tropic=acid_storm
        ultraviolet calm -
        copper_sky calm -
        slag_storm fall3 -
        eridium_dust fall2 desert,crater,bare grass=purple_rain snow=violet_aurora tropic=purple_rain
        red_snow fall2 snow,bare grass=blood_rain tropic=blood_rain desert=mars_storm crater=mars_storm
    """),
    *_more("film", """
        sepia calm -
        silent_film calm -
        western haze desert,crater,bare grass=indian_summer snow=nordic_light tropic=heat_wave
        horror_night fog -
        underwater fog -
        indian_summer haze -
        frosty_morning fall1 snow,bare grass=low_mist tropic=low_mist desert=heat_wave crater=heat_wave
        low_mist fog -
        cathedral_light calm -
        neon_rain fall2 grass,tropic,bare snow=vaporwave desert=vaporwave crater=vaporwave
        faded_photo calm -
        hard_light calm -
        heat_wave haze grass,desert,crater,tropic,bare snow=nordic_light
        overcast calm -
        moonlit_snow fall1 snow,bare grass=bright_night tropic=bright_night desert=bright_night crater=bright_night
        front_line fall2 desert,crater,bare grass=soot_fall snow=soot_fall tropic=soot_fall
        dream_sequence haze -
        nordic_light calm -
    """),
    # made for the quiet stretches between two stories: one idea each, nothing falls hard, nothing flashes
    *_more("quiet", """
        giant_sun haze -
        watercolour calm -
        honey_light haze -
        dandelions haze grass,tropic,bare snow=snow_globe desert=hourglass crater=hourglass
        forest_light haze grass,tropic,bare snow=first_light desert=honey_light crater=honey_light
        cloud_ceiling calm -
        pale_sun fog -
        thin_air calm -
        moon_at_noon calm -
        day_aurora calm -
        pearl_sky haze -
        diamond_dust calm snow,bare grass=pearl_sky tropic=lagoon desert=hourglass crater=hourglass
        lavender_haze haze -
        first_light haze -
        lagoon calm -
        snow_globe haze snow,bare grass=dandelions tropic=dandelions desert=hourglass crater=ember_drift
        held_breath fog -
        red_haze haze -
        ink_painting fog -
        ember_drift haze desert,crater,bare grass=red_haze snow=red_haze tropic=red_haze
        amethyst calm -
        oil_rainbow calm -
        cotton_candy haze -
        lava_lamp haze -
        hourglass haze grass,desert,crater,tropic,bare snow=diamond_dust
        moon_halo calm -
        silver_shafts fog -
        glow_worms haze -
        river_of_stars calm -
        ghost_lights fog -
        black_pearl calm -
        velvet_night calm -
        opal_night calm -
        sea_of_light fog -
        paper_lanterns haze -
        plankton haze -
    """),
)
LOOKS: dict[str, Look] = {look.name: look for look in (*_VANILLA, *_DLC, *_COMBOS, *_NEW)}
assert not set(LOOKS) & set(MOODS)               # a story means the mood, a player the look
# New weathers that change something a vanilla weather does not set back by itself, such as saturation, the colour of the snow or the light on the edges
# of a figure: all but these (tests compare this with pack/recipes.py).
_CLEAN = ("april_squall blue_hour bright_night cathedral_light cloudburst crystal_air frosty_morning hurricane lagoon low_mist moon_at_noon moon_halo moonlit_snow "
          "new_moon river_of_stars sleet whiteout").split()
LEAVES_TRACES = frozenset(look.layer for look in LOOKS.values() if look.needs_file and look.name not in _CLEAN)
# In these the light itself rises and sinks once in three minutes of the day. Rewinding at full speed would make them flicker (tests compare this with
# pack/recipes.py).
GLIMMERS = frozenset("WTU_" + name for name in """
    Aurora BlackBlizzard BubblegumFog ChargedFog Cloudburst DayAurora EmberDrift GhostLights GlowWorms HorrorNight Hurricane LavaLamp LowMist
    MilkFog OilRainbow OpalNight PaperLanterns PearlSky Plankton SeaOfLight SirenSky Underwater WallOfDust Watercolour Whiteout
""".split())
GROUPS = ("vanilla", "dlc", "combo", "storm", "sky", "colour", "film", "quiet")


# what the DLC maps call the usual weathers, and layers of the weather file that stand for several looks
_OTHER_NAMES = {"V_Snow_Light": "light_snow", "V_Snow_Medium": "snow", "V_Snow_Heavy": "heavy_snow", "B_Snow": "snow", "H_Clear": "clear", "Skip": "clear",
                "DisableWeather": "clear", "WTU_Snow": "snow", "WTU_Dust": "dust"}


def look_of(layer: str) -> str:
    """The look that shows this layer of the game, empty when there is none."""
    if not layer:
        return ""
    looks = [look for look in LOOKS.values() if not look.base]
    return next((look.name for look in looks if layer in (look.layer, *look.twins.values())), "") or _OTHER_NAMES.get(layer, "") \
        or next((look.name for look in looks if layer == look.classic), "")


@dataclass(frozen=True)
class Shown:
    """What one region is asked for. ``plain`` is the vanilla layer players without the file get to see, ``under`` the base sky that brings it
    closer to the new weather, where another one than that of the region does."""
    layer: str
    plain: str = ""
    look: str = ""                                # the look it became, when the world logic changed it
    under: str = ""


def _has(sky: str, layer: str) -> bool:
    return layer in SKIES.get(sky, frozenset())


def _plain(sky: str, climate: str, look: Look) -> tuple[str, str]:
    """The closest vanilla weather of this place and the base sky for it, or nothing where the sky has none. In the open world by comparing the
    numbers (pack/make_likeness.py), elsewhere by its place on the ladder."""
    if sky == WORLD and climate in OPEN_CLIMATES and look.name in LIKENESS:
        layer, _, under = LIKENESS[look.name].split()[OPEN_CLIMATES.index(climate)].partition("@")
        return layer, under
    return natural(sky, climate, look.mood) or "", ""


def resolve(name: str, sky: str, climate: str, world_logic: bool, file: bool, _depth: int = 0) -> Shown | None:
    """The layer for this look here. None: this place has no weather for it, the sky stays the game's own.

    ``name`` is a look or a mood of the ladder (stories speak in moods). ``file``: the weather file is installed."""
    file = file and sky in PACKED
    if climate == HALL:
        if world_logic:
            return None                           # it does not rain in a room
        climate = _SKY_CLIMATE.get(sky, BARE)     # but whoever wants it gets what falls outside
    if name in MOODS:
        if (layer := natural(sky, climate, name)) is not None:
            return Shown(layer, layer)
        return Shown(_CLASSIC[name]) if file and (not world_logic or sky in FORECAST_ONLY) else None
    look = LOOKS.get(name)
    if look is None or sky not in SKIES:
        return None
    if look.base:
        return Shown(look.layer, look.layer, name) if sky == WORLD else None
    if world_logic and look.home and climate not in look.home:
        other = look.instead.get(climate)
        if other is not None and _depth < 3:
            return resolve(other, sky, climate, True, file, _depth + 1)
        return resolve(look.mood, sky, climate, True, file)
    if look.needs_file:
        plain, under = _plain(sky, climate, look)
        return Shown(look.layer, plain, name, under) if file else (Shown(plain, plain, under=under) if plain else None)
    layer = look.twins.get(climate, look.layer) if sky == WORLD else look.layer
    if _has(sky, layer):
        return Shown(layer, layer, name)
    if look.home and climate in look.home and (own := natural(sky, climate, look.mood)) is not None:
        return Shown(own, own, name)              # the DLC's own version of the same weather
    if look.name == "clear" and (own := natural(sky, climate, "calm")) is not None:
        return Shown(own, own, name)
    if file and look.classic and (not world_logic or sky in FORECAST_ONLY):
        return Shown(look.classic, natural(sky, climate, look.mood) or "", name)
    if world_logic:
        return resolve(look.mood, sky, climate, True, file)
    return resolve(look.mood, sky, climate, False, file)


@lru_cache(64)
def tells(sky: str, climate: str, world_logic: bool, file: bool) -> bool:
    """Whether a story can be seen here: there is a weather for its moods, or at least one of the new ones."""
    return any(resolve(name, sky, climate, world_logic, file) is not None for name in (*MOODS, *(LOOKS if file else ())))
