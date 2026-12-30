"""The brand-new weathers, as recipes: own numbers, plain data. build_pack.py turns them into layers of the game's sky.

A recipe names a *carrier* (what falls from the sky and which clouds the engine draws) and changes colours, light, fog and
grading on top. Every parameter is one that Gearbox's own skies use, and stays inside the range they use (ranges.json, checked by
tests/test_pack.py). Only the colours of sand, snow and pollen and the saturation go their own way, between 0 and 1. Values are either one value for the whole day or a pair (day, night).

Colours are linear 0..1, except the names that end in LightColor or Albedo: those are 0..255.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# --- short names -> names of the game -------------------------------------------------------------------------------------
SCALARS = {
    "rain": "Rain_Intensity", "wet": "Rain_SaturateAmount", "snow": "Snow Intensity", "sand": "Sand Storm Intensity",
    "pollen": "Pollen_Intensity", "dry_lightning": "Lightning_Intensity_Dry", "storm_lightning": "Lightning_Intensity_Storm",
    "wind": "Wind_Strength", "layer_id": "Weather_Layer_Unique_ID", "is_storm": "Weather_Layer_IsStorm",
    "stars": "Star Brightness", "elpis": "Elpis Emissive Intensity", "aurora": "Skybox_AuroraGeneralBrightness",
    "aurora_far": "Skybox_Aurora_FarRangeBrightness", "sky_sphere": "Skybox_SkySphereBrightness", "sun_disc": "Skybox_EnableSun",
}
VECTORS = {
    "area1": "Cloudscape_WeatherArea01", "area3": "Cloudscape_WeatherArea03", "area4": "Cloudscape_WeatherArea04",
    "types": "Weather Types Global Offset", "rain_colour": "Rain_BaseColorMult", "snow_colour": "Snow_BaseColorMult",
    "sand_colour": "Sand_BaseColorMult", "pollen_colour": "Pollen_BaseColorMult",
}
# short name -> (kind, name)
PROPERTIES = {
    "sun_power": ("Float", "SunLight_Intensity"), "sun_kelvin": ("Float", "SunLight_Temperature"),
    "sun_use_kelvin": ("Boolean", "SunLight_bUseTemperature"), "sun_colour": ("Color", "SunLight_LightColor"),
    "sun_shafts": ("Float", "SunLight_VolumetricScatteringIntensity"),
    "cloud_shadow": ("Float", "SunLight_CloudShadowStrength"),
    "moon_power": ("Float", "MoonLight_Intensity"), "moon_colour": ("Color", "MoonLight_LightColor"),
    "sky_power": ("Float", "SkyLight_Intensity"),
    "sky_tint": ("LinearColor", "SkyAtmosphere_SkyLuminanceFactor"), "sky_scatter": ("LinearColor", "SkyAtmosphere_RayleighScattering"),
    "sky_scatter_scale": ("Float", "SkyAtmosphere_RayleighScatteringScale"),
    "haze": ("Float", "SkyAtmosphere_MieScatteringScale"), "haze_colour": ("LinearColor", "SkyAtmosphere_MieScattering"),
    "bounce": ("Float", "SkyAtmosphere_MultiScatteringFactor"),
    "fog": ("Float", "ExponentialHeightFog_FogDensity"), "fog_falloff": ("Float", "ExponentialHeightFog_FogHeightFalloff"),
    "fog_glow": ("LinearColor", "ExponentialHeightFog_FogInscatteringLuminance"),
    "fog_albedo": ("Color", "ExponentialHeightFog_VolumetricFogAlbedo"),
    "fog_thickness": ("Float", "ExponentialHeightFog_VolumetricFogExtinctionScale"),
    "fog_sky_tint": ("LinearColor", "ExponentialHeightFog_SkyAtmosphereAmbientContributionColorScale"),
    "exposure": ("Float", "PostProcess_Settings.AutoExposureBias"),
    "saturation": ("Vector4", "PostProcess_Settings.ColorSaturation"), "contrast": ("Vector4", "PostProcess_Settings.ColorContrast"),
    "gain": ("Vector4", "PostProcess_Settings.ColorGain"),
}

# --- neutral values ---------------------------------------------------------------------------------------------------------
# The precipitation colours of the game's material collection, and grading "off". Every recipe states all of them, so no weather
# ever inherits a colour from the one before.
NEUTRAL = {
    "rain_colour": (0.7, 0.7, 0.7, 0.0), "snow_colour": (0.8632, 0.8632, 0.8632, 0.0),
    "sand_colour": (0.594, 0.513, 0.39, 1.0), "pollen_colour": (1.0, 1.0, 1.0, 0.0),
    "saturation": (1.0, 1.0, 1.0, 1.0), "contrast": (1.0, 1.0, 1.0, 1.0), "gain": (1.0, 1.0, 1.0, 1.0),
}
DRY = {"rain": 0.0, "wet": 0.0, "snow": 0.0, "sand": 0.0, "pollen": 0.0, "dry_lightning": 0.0, "storm_lightning": 0.0,
       "wind": 0.2, "is_storm": 0.0}

_CLOUD = "Asset'/Game/Common/Weather/Cloudscape/GBX_Cloudscape/World/{0}/GBX_Cloudscape_W_{1}.GBX_Cloudscape_W_{1}'"
CLOUDS = {
    "fair": _CLOUD.format("Grasslands", "G_Primary"), "pollen": _CLOUD.format("Grasslands", "G_Pollen"),
    "fog": _CLOUD.format("Grasslands", "G_Foggy"), "rain_light": _CLOUD.format("Grasslands", "G_Rain_Light"),
    "rain": _CLOUD.format("Grasslands", "G_Rain_Medium"), "rain_heavy": _CLOUD.format("Grasslands", "G_Rain_Heavy"),
    "snow": _CLOUD.format("Mountains", "M_Snow_Medium"), "snow_heavy": _CLOUD.format("Mountains", "M_Snow_Heavy"),
    "dust": _CLOUD.format("Shatterlands", "S_Dust_Medium"), "dust_heavy": _CLOUD.format("Shatterlands", "S_Dust_Heavy"),
}
_FULL = {"area1": (1, 1, 1, 0), "area3": (1, 1, 1, 0), "area4": (1, 1, 1, 0)}
# What falls, everywhere: the "types" offset is the switch the game's own Global_ weathers use to work in every region.
CARRIERS = {
    "clear": {**DRY, "layer_id": 110, "area1": (-0.5, 0, 0, 0), "area3": (0, 1, 0, 0), "area4": (0.5, 0.5, 0, 0),
              "types": (0.5, 0.5, 0.5, 0.5)},
    "fog": {**DRY, **_FULL, "layer_id": 150, "is_storm": 1.0, "types": (0.5, 0.5, 0.5, 0.5)},
    "pollen": {**DRY, "layer_id": 110, "pollen": 0.33, "area1": (-0.5, 0, 0, 0), "area3": (1, 1, 0, 0), "area4": (1, 1, 0, 0),
               "types": (0.5, 0.5, 0.5, 0.5)},
    "rain": {**DRY, **_FULL, "layer_id": 122, "is_storm": 1.0, "rain": 1.0, "wet": 1.0, "wind": 0.6, "types": (0, 1, 0, 0)},
    "snow": {**DRY, "layer_id": 220, "is_storm": 1.0, "snow": 1.0, "wind": 0.6, "area1": (0.7, 1, 1, 0), "area3": (1, 1, 1, 0),
             "area4": (0.9, 1, 1, 0), "types": (0, 0, 1, 0)},
    "dust": {**DRY, **_FULL, "layer_id": 320, "is_storm": 1.0, "sand": 1.0, "wind": 1.0, "types": (1, 0, 0, 0)},
}


@dataclass(frozen=True)
class Recipe:
    name: str                       # layer name, always with the prefix WTU_
    carrier: str
    clouds: str
    values: dict = field(default_factory=dict)
    in_seconds: float = 20.0        # how long the clouds take to arrive


def _r(name: str, carrier: str, clouds: str, in_seconds: float = 20.0, **values) -> Recipe:
    return Recipe("WTU_" + name, carrier, clouds, values, in_seconds)


# --- resets everything a recipe may change that a vanilla weather does not state itself ---------------------------------------
RESET = _r("Neutral", "clear", "fair", 10.0)

# --- the usual weathers, for DLC maps whose sky does not have them --------------------------------------------------------------
CLASSICS = (
    _r("Clear", "clear", "fair"),
    _r("Pollen", "pollen", "pollen"),
    _r("Drizzle", "rain", "rain_light", rain=0.35, wet=0.5, wind=0.3, cloud_shadow=0.7),
    _r("Rain", "rain", "rain", rain=0.65, wet=0.9, cloud_shadow=0.9, sky_tint=((0.8, 0.86, 0.95), (0.33, 0.37, 0.42))),
    _r("Downpour", "rain", "rain_heavy", wind=1.0, storm_lightning=0.5, cloud_shadow=1.0,
       sky_tint=((0.62, 0.68, 0.78), (0.26, 0.29, 0.34)), fog=0.06),
    _r("Fog", "fog", "fog", fog=0.09, fog_falloff=0.015, fog_albedo=(176, 186, 188), fog_thickness=1.4),
    _r("Snow", "snow", "snow", snow=0.5, wind=0.3, sun_kelvin=9500),
    _r("Snowstorm", "snow", "snow_heavy", wind=1.0, sun_kelvin=11000, fog=0.06, fog_albedo=(188, 208, 214)),
    _r("Dust", "dust", "dust", sand=0.55, wind=0.5, sun_kelvin=4600, fog_albedo=(222, 190, 160)),
    _r("Sandstorm", "dust", "dust_heavy", sun_kelvin=3900, fog=0.05, fog_albedo=(226, 184, 150),
       sky_tint=((0.72, 0.56, 0.4), (0.3, 0.23, 0.17))),
)

# --- epic storms ----------------------------------------------------------------------------------------------------------------
STORMS = (
    _r("ThunderFury", "rain", "rain_heavy", wind=1.0, storm_lightning=1.5, dry_lightning=1.0, rain_colour=(0.5, 0.56, 0.68, 0),
       sky_tint=((0.36, 0.41, 0.52), (0.16, 0.18, 0.25)), sun_kelvin=8200, cloud_shadow=1.0, fog=0.08,
       fog_albedo=(140, 150, 165), contrast=(1.08, 1.08, 1.08, 1)),
    _r("DryLightning", "clear", "rain_heavy", dry_lightning=1.5, storm_lightning=0.6, wind=0.9, is_storm=1.0,
       area1=(1, 1, 1, 0), area3=(1, 1, 1, 0), area4=(1, 1, 1, 0), types=(0, 0, 0, 0),
       sky_tint=((0.52, 0.42, 0.5), (0.2, 0.15, 0.24)), sun_kelvin=5200, cloud_shadow=1.0),
    _r("Whiteout", "snow", "snow_heavy", snow=2.1, wind=1.0, sun_kelvin=12000, fog=0.28, fog_falloff=0.004,
       fog_albedo=(204, 218, 230), fog_thickness=2.4, sky_tint=((0.9, 0.95, 1.0), (0.34, 0.38, 0.45))),
    _r("Monsoon", "rain", "rain_heavy", wind=1.0, storm_lightning=0.9, rain_colour=(0.3, 0.55, 0.8, 0),
       sky_tint=((0.42, 0.66, 0.68), (0.14, 0.25, 0.3)), sky_scatter=((0.2, 0.68, 0.9), (0.22, 0.55, 0.9)), fog=0.12,
       fog_albedo=(130, 172, 168), fog_thickness=1.6),
    _r("EmberStorm", "dust", "dust_heavy", sand=1.5, sand_colour=(1.0, 0.3, 0.05, 1), dry_lightning=0.8, sun_kelvin=2500,
       sky_scatter=(0.95, 0.34, 0.1), sky_tint=((1.0, 0.46, 0.2), (0.5, 0.16, 0.05)), fog=0.08, fog_albedo=(255, 118, 48),
       fog_glow=((0.0, 0.0, 0.0), (0.16, 0.035, 0.004)), gain=(1.08, 1.0, 0.94, 1)),
    _r("VolcanicAsh", "snow", "dust_heavy", snow=1.1, snow_colour=(0.03, 0.026, 0.024, 0), wind=0.45, dry_lightning=0.6,
       sun_kelvin=2900, sky_tint=((0.42, 0.31, 0.25), (0.2, 0.1, 0.06)), fog=0.12, fog_albedo=(104, 88, 80), fog_thickness=1.8,
       fog_glow=((0.0, 0.0, 0.0), (0.07, 0.016, 0.004)), saturation=(0.8, 0.8, 0.8, 1)),
)

# --- magical skies ----------------------------------------------------------------------------------------------------------------
SKIES = (
    _r("Aurora", "clear", "fair", aurora=(1.2, 9.0), aurora_far=(0.3, 1.0), stars=(0.25, 1.0), sky_power=(1.0, 1.45),
       sky_tint=((0.72, 1.0, 0.9), (0.26, 0.5, 0.42)), moon_colour=(170, 255, 214)),
    _r("StarOcean", "clear", "fair", stars=(0.35, 1.0), sky_sphere=(2.12, 9.0), aurora=(0.25, 0.4), sky_power=(1.0, 1.35),
       haze=(0.004, 0.001), sky_tint=((0.86, 0.9, 1.0), (0.24, 0.28, 0.42))),
    _r("BloodMoon", "clear", "fair", elpis=(1.0, 5.0), moon_colour=(255, 62, 40), moon_power=(1256.0, 160.0),
       sky_tint=((1.0, 0.68, 0.62), (0.62, 0.1, 0.08)), sky_scatter=((0.5, 0.36, 0.6), (0.9, 0.12, 0.1)),
       fog_glow=((0.0, 0.0, 0.0), (0.1, 0.006, 0.004)), stars=(0.25, 0.7), wind=0.1),
    _r("ElpisGlow", "clear", "fair", elpis=(3.0, 5.0), moon_power=(1256.0, 220.0), moon_colour=(196, 214, 255), sky_power=(1.0, 1.7),
       sky_tint=((0.86, 0.92, 1.0), (0.36, 0.44, 0.66)), stars=(0.25, 0.8)),
    _r("Eclipse", "clear", "fair", sun_power=(70.0, 25.12), sun_kelvin=11000, sky_power=(0.55, 1.0), stars=1.0,
       sky_sphere=(4.0, 4.0), elpis=(2.5, 2.0), sky_tint=((0.1, 0.11, 0.17), (0.2, 0.22, 0.3)), wind=0.1,
       aurora=(0.8, 0.5), exposure=(0.35, 0.23)),
    _r("PhaseStorm", "rain", "rain_heavy", rain=0.5, wet=0.6, wind=1.0, dry_lightning=1.5, storm_lightning=0.4,
       rain_colour=(0.62, 0.22, 1.0, 0), sky_scatter=((0.62, 0.22, 1.0), (0.7, 0.2, 1.0)),
       sky_tint=((0.7, 0.4, 1.0), (0.32, 0.12, 0.5)), fog=0.05, fog_albedo=(176, 112, 255), aurora=(1.5, 4.0)),
)

# --- crazy colours ----------------------------------------------------------------------------------------------------------------
COLOURS = (
    _r("GoldenRain", "rain", "rain_light", rain=0.9, wet=0.7, wind=0.2, rain_colour=(1.0, 0.68, 0.1, 0), sun_kelvin=3400,
       sky_tint=((1.0, 0.84, 0.52), (0.5, 0.36, 0.14)), fog=0.03, fog_albedo=(255, 214, 128), sun_shafts=2.5),
    _r("AcidStorm", "rain", "rain_heavy", wind=0.9, storm_lightning=1.1, rain_colour=(0.24, 1.0, 0.06, 0),
       sky_scatter=((0.36, 1.0, 0.2), (0.3, 1.0, 0.2)), sky_tint=((0.56, 0.95, 0.36), (0.14, 0.36, 0.08)), fog=0.1,
       fog_albedo=(132, 214, 92), fog_glow=((0.0, 0.0, 0.0), (0.012, 0.06, 0.004)), fog_thickness=1.5),
    _r("CandyRain", "rain", "rain_light", rain=0.75, wet=0.6, wind=0.15, pollen=0.5, rain_colour=(1.0, 0.3, 0.66, 0),
       pollen_colour=(1.0, 0.5, 0.86, 0), sky_scatter=((0.92, 0.5, 0.86), (0.9, 0.36, 0.82)),
       sky_tint=((1.0, 0.72, 0.92), (0.46, 0.2, 0.4)), fog=0.03, fog_albedo=(255, 190, 228), gain=(1.06, 1.0, 1.05, 1)),
    _r("Vaporwave", "clear", "fair", sky_scatter=((0.86, 0.26, 1.0), (0.4, 0.22, 1.0)), sky_tint=((1.0, 0.5, 0.92), (0.44, 0.2, 0.72)),
       sun_kelvin=3300, aurora=(1.0, 5.0), aurora_far=(0.2, 0.8), stars=(0.5, 1.0), fog=0.05, fog_albedo=(255, 140, 226),
       fog_glow=((0.0, 0.0, 0.0), (0.04, 0.006, 0.07)), moon_colour=(140, 220, 255), gain=(1.05, 0.98, 1.1, 1)),
    _r("BlackRain", "rain", "rain_heavy", wind=0.8, rain_colour=(0.012, 0.012, 0.016, 0), storm_lightning=0.35,
       sky_tint=((0.3, 0.31, 0.33), (0.12, 0.12, 0.14)), fog=0.07, fog_albedo=(96, 98, 102),
       saturation=(0.55, 0.55, 0.55, 1), contrast=(1.1, 1.1, 1.1, 1)),
)

# --- cinematic moods ----------------------------------------------------------------------------------------------------------------
MOODS = (
    _r("GoldenHour", "pollen", "pollen", pollen=0.18, sun_kelvin=2650, sun_shafts=5.0, sky_scatter=((0.42, 0.5, 0.86), (0.381, 0.507, 1.0)),
       sky_tint=((1.0, 0.8, 0.56), (0.44, 0.36, 0.3)), fog=0.03, fog_albedo=(255, 206, 150), haze=(0.02, 0.004),
       gain=(1.08, 1.02, 0.94, 1)),
    _r("Noir", "rain", "rain", rain=0.85, wet=1.0, wind=0.4, storm_lightning=0.3, saturation=(0.0, 0.0, 0.0, 1),
       contrast=(1.25, 1.25, 1.25, 1), sky_tint=((0.55, 0.55, 0.55), (0.26, 0.26, 0.26)), fog=0.07, fog_albedo=(168, 168, 168)),
    _r("SilentAsh", "snow", "fog", snow=0.38, snow_colour=(0.3, 0.29, 0.28, 0), wind=0.1, fog=0.55, fog_falloff=0.01,
       fog_albedo=(158, 156, 152), fog_thickness=3.4, sky_tint=((0.66, 0.65, 0.62), (0.2, 0.2, 0.2)),
       saturation=(0.5, 0.5, 0.5, 1)),
    _r("PastelDream", "pollen", "pollen", pollen=0.55, sky_scatter=((0.62, 0.76, 1.0), (0.56, 0.6, 1.0)),
       sky_tint=((1.0, 0.94, 0.98), (0.5, 0.46, 0.6)), fog=0.05, fog_albedo=(248, 222, 236), haze=(0.03, 0.01),
       saturation=(0.86, 0.86, 0.86, 1), gain=(1.08, 1.05, 1.08, 1), wind=0.1),
    _r("BlueHour", "clear", "fair", sun_power=(520.0, 25.12), sun_kelvin=12000, sky_scatter=((0.16, 0.34, 1.0), (0.2, 0.4, 1.0)),
       sky_tint=((0.32, 0.46, 0.92), (0.24, 0.32, 0.62)), stars=(0.6, 1.0), sky_power=(0.9, 1.3), exposure=(0.3, 0.23)),
    # the two most frequent complaints about this sky: "everything is covered in grey fog" and "at night I see nothing"
    _r("CrystalAir", "clear", "fair", fog=0.0008, fog_thickness=0.1, haze=(0.001, 0.0005), stars=(0.35, 1.0), wind=0.1),
    _r("BrightNight", "clear", "fair", fog=0.002, fog_thickness=0.2, moon_power=(1256.0, 420.0), moon_colour=(206, 222, 255),
       sky_power=(1.0, 2.6), exposure=(0.23, 0.8), stars=(0.35, 1.0), sky_tint=((0.86, 0.92, 1.0), (0.5, 0.58, 0.78)), wind=0.1),
)

NEW = STORMS + SKIES + COLOURS + MOODS
ALL = (RESET, *CLASSICS, *NEW)


def values_of(recipe: Recipe) -> dict:
    """Everything the layer states: neutral values, the carrier's, the recipe's own."""
    return {**NEUTRAL, **CARRIERS[recipe.carrier], **recipe.values}
