"""Every weather the mod offers, and which of the game's sky layers it is in which part of the world.

Three kinds, and the window says which is which:
- vanilla and combo: every player sees them, only the host has the mod;
- new: drawn by the optional weather file. A player without it sees the closest vanilla weather instead.

Names of layers and skies: NCS table ``timeofdaycycle``, build 26007962.
"""

from __future__ import annotations

from dataclasses import dataclass, field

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
    "tod_cello_p": "", "tod_mandolin_p": "", "tod_tuba": "", "tod_raid1_p": "", "tod_raid2": "",
}.items()}
PACKED = frozenset(SKIES) - {"tod_intro_p"}       # skies the weather file adds to (the prologue's knows too few parameters)
DAY_SECONDS = {"tod_harmonica": 5730.0, "tod_city": 6740.0, "tod_intro_p": 6740.0}
DEFAULT_BASE = {WORLD: "Grasslands_Default_Cycle", "tod_intro_p": "Grasslands_Default_Cycle", "tod_cowbell_p": "VotD_Default_Cycle", "tod_banjo": "Banjo_Default_Cycle_Snow",
                "tod_harp_p": "Harp_Default_Cycle", "tod_harmonica": "Harmonica_Solstice", "tod_city": "City_Default_New EV",
                "tod_cello_p": "Cello_Default_Cycle", "tod_mandolin_p": "Mandolin_Default_Cycle", "tod_tuba": "Tuba_Default_Cycle",
                "tod_raid1_p": "Raid1_Default_Cycle", "tod_raid2": "Raid2_Default_Cycle_Base"}

# --- climates: what the sky of a region does by nature ------------------------------------------------------------------------------
GRASS, SNOW, DESERT, CRATER, TROPIC, BARE = "grass", "snow", "desert", "crater", "tropic", "bare"
_BASES = {"grasslands_default_cycle": GRASS, "grasslands_start": GRASS, "prison_intro": GRASS, "return_from_elpis": GRASS,
          "mountains_default_cycle": SNOW, "mountains_fortress_default_cycle": SNOW, "shattered_lands_default_cycle": DESERT,
          "shattered_lands_crater_default_cycle": CRATER}
WORLD_BASES = frozenset(_BASES)
_SKY_CLIMATE = {"tod_cowbell_p": SNOW, "tod_banjo": SNOW, "tod_harp_p": DESERT, "tod_harmonica": TROPIC}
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
# New weathers that change something a vanilla weather does not set back by itself (tests compare this with pack/recipes.py).
LEAVES_TRACES = frozenset({"WTU_ThunderFury", "WTU_EmberStorm", "WTU_VolcanicAsh", "WTU_CandyRain", "WTU_Vaporwave", "WTU_BlackRain",
                           "WTU_GoldenHour", "WTU_Noir", "WTU_SilentAsh", "WTU_PastelDream"})


def climate_of(sky: str, base: str) -> str:
    return _BASES.get(base.casefold(), GRASS) if sky in (WORLD, "tod_intro_p") else _SKY_CLIMATE.get(sky, BARE)


def natural(sky: str, climate: str, mood: str) -> str | None:
    ladder = _NATURE.get((sky, climate))
    return ladder[MOODS.index(mood)] if ladder else None


@dataclass(frozen=True)
class Look:
    """One weather. ``mood`` is its place on the natural ladder; ``home`` the climates where it belongs (empty = everywhere)."""
    name: str
    group: str                                    # vanilla, dlc, combo, storm, sky, colour, film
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


_GRASSLAND, _RANGE = "Grasslands_Default_Cycle", "Mountains_Default_Cycle"
_BURN, _RIM = "Shattered_Lands_Default_Cycle", "Shattered_Lands_Crater_Default_Cycle"
_COMBOS = (
    _c("crater_inferno", "wild", "S_Crater", _RIM), _c("nuclear_winter", "fall3", "Global_Snow", _RIM),
    _c("red_night", "fall3", "Global_BLOODRAIN", _BURN, 0.0), _c("ghost_hour", "wild", "Global_Spooky", _RANGE, 3.0),
    _c("frozen_desert", "fall3", "Global_Snow", _BURN), _c("desert_rain", "fall3", "G_Rain_Heavy", _BURN),
    _c("poison_dawn", "wild", "S_Poison", _GRASSLAND, 5.6), _c("prison_mist", "fog", "G_Foggy", "Prison_Intro"),
    _c("homecoming", "calm", "G_Clear", "Return_From_Elpis"), _c("alpine_bloom", "haze", "G_Pollen_Light", _RANGE, 19.0),
    _c("rust_storm", "fall3", "Global_Dust", _GRASSLAND, 19.0), _c("silver_night", "fall1", "M_Snow_Light", _GRASSLAND, 0.0),
    _c("storm_over_ice", "fall3", "G_Rain_Heavy", _RANGE), _c("burning_evening", "calm", "S_Clear", _RIM, 19.6),
)


def _n(name: str, group: str, mood: str, layer: str, home: str = "", **instead: str) -> Look:
    return Look(name, group, mood, "WTU_" + layer, frozenset(home.split()), instead=instead)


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
)
LOOKS: dict[str, Look] = {look.name: look for look in (*_VANILLA, *_DLC, *_COMBOS, *_NEW)}
assert not set(LOOKS) & set(MOODS)               # a story means the mood, a player the look
GROUPS = ("vanilla", "dlc", "combo", "storm", "sky", "colour", "film")


@dataclass(frozen=True)
class Shown:
    """What one region is asked for. ``plain`` is the vanilla layer players without the file get to see."""
    layer: str
    plain: str = ""
    look: str = ""                                # the look it became, when the world logic changed it


def _has(sky: str, layer: str) -> bool:
    return layer in SKIES.get(sky, frozenset())


def _plain(sky: str, climate: str, mood: str) -> str:
    """The closest vanilla weather of this place, or nothing where the sky has none."""
    return natural(sky, climate, mood) or ""


def resolve(name: str, sky: str, climate: str, world_logic: bool, file: bool, _depth: int = 0) -> Shown | None:
    """The layer for this look here. None: this place has no weather for it, the sky stays the game's own.

    ``name`` is a look or a mood of the ladder (stories speak in moods). ``file``: the weather file is installed."""
    file = file and sky in PACKED
    if name in MOODS:
        if (layer := natural(sky, climate, name)) is not None:
            return Shown(layer, layer)
        return Shown(_CLASSIC[name]) if file and not world_logic and sky in SKIES else None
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
        plain = _plain(sky, climate, look.mood)
        return Shown(look.layer, plain, name) if file else (Shown(plain, plain) if plain else None)
    layer = look.twins.get(climate, look.layer) if sky == WORLD else look.layer
    if _has(sky, layer):
        return Shown(layer, layer, name)
    if look.home and climate in look.home and (own := natural(sky, climate, look.mood)) is not None:
        return Shown(own, own, name)              # the DLC's own version of the same weather
    if look.name == "clear" and (own := natural(sky, climate, "calm")) is not None:
        return Shown(own, own, name)
    if world_logic:
        return resolve(look.mood, sky, climate, True, file)
    if file and look.classic:
        return Shown(look.classic, _plain(sky, climate, look.mood), name)
    return resolve(look.mood, sky, climate, False, file)
