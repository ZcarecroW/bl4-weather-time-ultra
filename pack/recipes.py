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

# ==== the second and third helping ================================================================================================
_ICE, _ALL = (0, 1, 1, 0), (1, 1, 1, 0)           # "types": rain and snow at once; everything at once
_NIGHT_BLUE = (0.2, 0.25, 0.4)

STORMS += (
    _r("Sleet", "rain", "snow", rain=0.55, wet=0.8, snow=0.7, types=_ICE, wind=0.8, sun_kelvin=9000, cloud_shadow=0.9,
       sky_tint=((0.66, 0.72, 0.8), (0.26, 0.3, 0.36)), fog=0.07, fog_albedo=(170, 184, 194)),
    _r("MudRain", "rain", "dust_heavy", rain=0.9, sand=0.7, types=(1, 1, 0, 0), wind=0.9, rain_colour=(0.42, 0.26, 0.12, 0),
       sand_colour=(0.5, 0.34, 0.2, 1), sun_kelvin=4200, sky_tint=((0.62, 0.48, 0.34), (0.26, 0.19, 0.13)), fog=0.09, fog_albedo=(176, 136, 98)),
    _r("IceStorm", "snow", "snow_heavy", snow=1.5, rain=0.4, wet=0.5, types=_ICE, wind=1.0, storm_lightning=0.7, snow_colour=(0.62, 0.84, 1.0, 0),
       sun_kelvin=14000, sky_tint=((0.56, 0.74, 0.96), (0.2, 0.3, 0.46)), fog=0.12, fog_albedo=(168, 204, 236), fog_thickness=1.8),
    _r("Thundersnow", "snow", "snow_heavy", snow=1.3, wind=0.9, storm_lightning=1.4, dry_lightning=0.7, sun_kelvin=10000,
       sky_tint=((0.46, 0.5, 0.62), (0.19, 0.21, 0.3)), fog=0.09, fog_albedo=(166, 176, 196), cloud_shadow=1.0),
    _r("Cloudburst", "rain", "rain_heavy", wind=0.7, storm_lightning=0.4, sky_tint=((0.34, 0.4, 0.46), (0.14, 0.17, 0.21)), cloud_shadow=1.0,
       fog=0.2, fog_falloff=0.008, fog_albedo=(138, 150, 158), fog_thickness=2.2),
    _r("WarmDownpour", "rain", "rain", rain=0.95, wind=0.3, rain_colour=(0.85, 0.72, 0.56, 0), sun_kelvin=3600, sun_shafts=3.0,
       sky_tint=((0.96, 0.78, 0.6), (0.36, 0.27, 0.22)), fog=0.07, fog_albedo=(214, 188, 156)),
    _r("Hurricane", "rain", "rain_heavy", wind=1.0, storm_lightning=1.0, sky_tint=((0.3, 0.38, 0.4), (0.12, 0.17, 0.19)), cloud_shadow=1.0,
       sky_scatter=((0.24, 0.5, 0.6), (0.2, 0.44, 0.6)), fog=0.3, fog_falloff=0.006, fog_albedo=(120, 142, 146), fog_thickness=2.8),
    _r("WallOfDust", "dust", "dust_heavy", sand=1.5, sun_kelvin=3300, fog=0.6, fog_falloff=0.005, fog_albedo=(206, 152, 100), fog_thickness=3.2,
       sky_tint=((0.66, 0.44, 0.26), (0.26, 0.17, 0.1))),
    _r("BlackBlizzard", "dust", "dust_heavy", sand=1.4, sand_colour=(0.09, 0.075, 0.065, 1), sun_kelvin=3000, fog=0.3, fog_falloff=0.006,
       fog_albedo=(74, 62, 54), fog_thickness=2.6, sky_tint=((0.3, 0.24, 0.2), (0.13, 0.1, 0.08)), dry_lightning=0.4),
    _r("MarsStorm", "dust", "dust", sand=1.0, sand_colour=(0.9, 0.36, 0.16, 1), sun_kelvin=5200, sky_scatter=((0.8, 0.5, 0.34), (0.7, 0.4, 0.3)),
       sky_tint=((1.0, 0.64, 0.42), (0.34, 0.2, 0.15)), fog=0.06, fog_albedo=(236, 152, 104)),
    _r("DirtyThunder", "dust", "dust_heavy", sand=1.1, dry_lightning=1.5, storm_lightning=0.6, sky_tint=((0.46, 0.36, 0.34), (0.2, 0.15, 0.16)),
       sun_kelvin=4000, cloud_shadow=1.0, fog=0.1, fog_albedo=(150, 122, 108)),
    _r("RainOfFire", "rain", "dust_heavy", rain=0.8, wet=0.0, wind=0.6, rain_colour=(1.0, 0.24, 0.02, 0), dry_lightning=0.7, sun_kelvin=2600,
       sky_scatter=(0.9, 0.3, 0.12), sky_tint=((0.86, 0.34, 0.16), (0.42, 0.12, 0.05)), fog=0.08, fog_albedo=(226, 96, 44),
       fog_glow=((0.0, 0.0, 0.0), (0.12, 0.026, 0.003))),
    _r("SparkStorm", "snow", "rain_heavy", snow=0.9, snow_colour=(0.35, 0.78, 1.0, 0), wind=1.0, dry_lightning=1.5, storm_lightning=0.9,
       sun_kelvin=13000, sky_tint=((0.4, 0.52, 0.8), (0.16, 0.22, 0.42)), fog=0.05, fog_albedo=(126, 178, 255)),
    _r("ChargedFog", "fog", "rain_heavy", fog=0.4, fog_falloff=0.008, fog_albedo=(164, 172, 196), fog_thickness=2.8, dry_lightning=1.3,
       storm_lightning=0.8, sky_tint=((0.6, 0.62, 0.74), (0.24, 0.25, 0.34)), wind=0.3),
    _r("SootFall", "snow", "fog", snow=0.8, snow_colour=(0.012, 0.012, 0.012, 0), wind=0.25, fog=0.16, fog_albedo=(92, 90, 88), fog_thickness=2.2,
       sky_tint=((0.4, 0.38, 0.36), (0.16, 0.15, 0.15)), saturation=(0.6, 0.6, 0.6, 1), sun_kelvin=4600),
    _r("AprilSquall", "rain", "rain_light", rain=0.85, wet=0.8, wind=1.0, sun_kelvin=5200, sun_shafts=6.0, cloud_shadow=0.6,
       sky_tint=((0.92, 0.95, 1.0), (0.3, 0.34, 0.42)), fog=0.02, fog_albedo=(206, 216, 226)),
)

SKIES += (
    _r("CrimsonAurora", "clear", "fair", aurora=(1.5, 10.0), aurora_far=(0.3, 1.0), stars=(0.25, 0.9), sky_power=(1.0, 1.4),
       sky_tint=((1.0, 0.74, 0.76), (0.56, 0.16, 0.2)), sky_scatter=((0.6, 0.4, 0.8), (0.95, 0.2, 0.3)), moon_colour=(255, 150, 150)),
    _r("VioletAurora", "clear", "fair", aurora=(1.5, 11.0), aurora_far=(0.3, 1.0), stars=(0.3, 1.0), sky_power=(1.0, 1.45),
       sky_tint=((0.88, 0.76, 1.0), (0.36, 0.2, 0.62)), sky_scatter=((0.5, 0.4, 1.0), (0.6, 0.24, 1.0)), moon_colour=(206, 168, 255)),
    _r("SolarStorm", "clear", "fair", aurora=(5.0, 15.0), aurora_far=(1.0, 1.0), dry_lightning=0.5, stars=(0.2, 0.6), sky_power=(1.0, 1.8),
       sky_tint=((1.0, 0.92, 0.7), (0.5, 0.56, 0.36)), sun_kelvin=8800, wind=0.6),
    _r("PolarNight", "clear", "fair", sun_power=(110.0, 25.12), sun_kelvin=13000, stars=(0.8, 1.0), aurora=(2.0, 5.0), sky_sphere=(3.0, 4.0),
       sky_tint=((0.2, 0.27, 0.46), (0.17, 0.22, 0.38)), sky_power=(0.7, 1.1), exposure=(0.4, 0.4)),
    _r("MidnightSun", "clear", "fair", moon_power=(1256.0, 1100.0), moon_colour=(255, 196, 118), sky_power=(1.0, 2.4), stars=(0.1, 0.1),
       sky_tint=((1.0, 0.86, 0.68), (0.96, 0.62, 0.38)), sky_scatter=((0.42, 0.5, 0.86), (0.86, 0.52, 0.34)), exposure=(0.23, 0.6),
       fog_glow=((0.0, 0.0, 0.0), (0.05, 0.026, 0.008))),
    _r("HarvestMoon", "clear", "fair", elpis=(1.5, 4.0), moon_power=(1256.0, 300.0), moon_colour=(255, 176, 92), stars=(0.25, 0.7),
       sky_tint=((1.0, 0.9, 0.78), (0.5, 0.34, 0.2)), fog=0.02, fog_albedo=(255, 212, 160), sky_power=(1.0, 1.4)),
    _r("IceMoon", "clear", "fair", elpis=(2.0, 4.5), moon_power=(1256.0, 380.0), moon_colour=(150, 206, 255), stars=(0.3, 1.0),
       sky_tint=((0.82, 0.92, 1.0), (0.22, 0.38, 0.66)), haze=(0.002, 0.001), sky_power=(1.0, 1.5)),
    _r("JadeMoon", "clear", "fair", elpis=(1.0, 4.0), moon_power=(1256.0, 260.0), moon_colour=(120, 255, 160), stars=(0.25, 0.8),
       sky_tint=((0.84, 1.0, 0.86), (0.18, 0.46, 0.26)), sky_scatter=((0.36, 0.62, 0.8), (0.24, 0.9, 0.46)), fog=0.02, fog_albedo=(176, 236, 188)),
    _r("NewMoon", "clear", "fair", elpis=(0.3, 0.0), moon_power=(1256.0, 12.0), stars=(0.35, 1.0), sky_sphere=(2.12, 6.0),
       sky_tint=((0.9, 0.93, 1.0), (0.1, 0.12, 0.2)), sky_power=(1.0, 0.6), haze=(0.004, 0.001)),
    _r("Stardust", "snow", "fair", snow=0.16, snow_colour=(1.0, 0.94, 0.76, 0), wind=0.1, stars=(0.6, 1.0), sky_sphere=(3.0, 8.0), is_storm=0.0,
       sky_tint=((0.9, 0.9, 1.0), _NIGHT_BLUE), sky_power=(1.0, 1.4), haze=(0.004, 0.001)),
    _r("Nebula", "clear", "fair", sky_sphere=(5.0, 16.0), stars=(0.6, 1.0), aurora=(0.6, 2.5), sky_tint=((0.8, 0.62, 1.0), (0.4, 0.2, 0.56)),
       sky_scatter=((0.6, 0.34, 1.0), (0.7, 0.26, 0.9)), moon_colour=(226, 170, 255), sky_power=(1.0, 1.4)),
    _r("DeepSpace", "clear", "fair", sun_power=(900.0, 25.12), stars=1.0, sky_sphere=(9.0, 12.0), haze=0.0002, sky_scatter_scale=0.006,
       sky_tint=((0.12, 0.13, 0.2), (0.1, 0.11, 0.18)), sky_power=(0.6, 0.9), elpis=(3.0, 3.5), fog=0.0006, fog_thickness=0.1),
    _r("RedGiant", "clear", "fair", sun_kelvin=2500, sun_shafts=4.0, sky_scatter=((0.95, 0.3, 0.16), (0.7, 0.2, 0.18)),
       sky_tint=((1.0, 0.5, 0.36), (0.44, 0.14, 0.12)), fog=0.03, fog_albedo=(255, 140, 104), stars=(0.35, 0.7), gain=(1.08, 0.98, 0.94, 1)),
    _r("BlueGiant", "clear", "fair", sun_kelvin=18000, sun_shafts=3.0, sky_scatter=((0.14, 0.4, 1.3), (0.16, 0.34, 1.0)),
       sky_tint=((0.66, 0.84, 1.3), (0.2, 0.3, 0.6)), haze=(0.004, 0.001), stars=(0.3, 0.9), exposure=(0.35, 0.23)),
    _r("RingOfFire", "clear", "fair", sun_power=(160.0, 25.12), sun_kelvin=2500, stars=(0.7, 0.8), sky_sphere=(3.0, 4.0), sky_power=(0.6, 1.0),
       sky_scatter=((0.95, 0.34, 0.12), (0.5, 0.2, 0.3)), sky_tint=((0.34, 0.16, 0.12), (0.22, 0.12, 0.14)), exposure=(0.4, 0.23), wind=0.1,
       fog_glow=((0.05, 0.014, 0.002), (0.03, 0.006, 0.002))),
    _r("CometNight", "snow", "fair", snow=0.1, snow_colour=(0.6, 0.86, 1.0, 0), wind=1.0, is_storm=0.0, stars=(0.5, 1.0), sky_sphere=(3.0, 11.0),
       aurora=(0.4, 1.2), sky_tint=((0.84, 0.92, 1.0), (0.18, 0.26, 0.46)), haze=(0.004, 0.001)),
    _r("SirenSky", "clear", "fair", aurora=(2.0, 7.0), aurora_far=(0.4, 0.9), sky_scatter=((0.3, 0.5, 1.2), (0.5, 0.2, 1.1)),
       sky_tint=((0.7, 0.76, 1.1), (0.34, 0.24, 0.72)), stars=(0.4, 1.0), moon_colour=(120, 196, 255), dry_lightning=0.3, fog=0.02,
       fog_albedo=(150, 160, 255)),
    _r("VaultLight", "clear", "fair", sun_kelvin=3000, sun_shafts=6.0, sky_scatter=((0.7, 0.4, 0.8), (0.62, 0.3, 0.8)), aurora=(0.8, 3.0),
       sky_tint=((1.0, 0.76, 0.72), (0.5, 0.32, 0.46)), fog=0.05, fog_albedo=(255, 206, 150), fog_glow=((0.0, 0.0, 0.0), (0.06, 0.04, 0.012)),
       moon_colour=(255, 214, 150)),
)

COLOURS += (
    _r("CherryBlossoms", "snow", "fair", snow=0.4, snow_colour=(1.0, 0.44, 0.62, 0), wind=0.15, is_storm=0.0, sun_kelvin=4800,
       sky_tint=((1.0, 0.9, 0.94), (0.42, 0.34, 0.44)), fog=0.02, fog_albedo=(255, 222, 232)),
    _r("TurquoiseSnow", "snow", "snow", snow=0.8, snow_colour=(0.1, 0.9, 0.82, 0), wind=0.3, sky_scatter=((0.2, 0.8, 0.9), (0.14, 0.7, 0.8)),
       sky_tint=((0.7, 1.0, 0.98), (0.2, 0.42, 0.44)), fog=0.04, fog_albedo=(172, 240, 236)),
    _r("GoldenGlitter", "snow", "fair", snow=0.55, snow_colour=(1.0, 0.66, 0.12, 0), wind=0.1, is_storm=0.0, sun_kelvin=3200, sun_shafts=4.0,
       sky_tint=((1.0, 0.86, 0.6), (0.46, 0.34, 0.16)), fog=0.03, fog_albedo=(255, 220, 150)),
    _r("Confetti", "snow", "fair", snow=0.7, sand=0.25, rain=0.2, wet=0.0, pollen=0.6, types=_ALL, wind=0.3, is_storm=0.0,
       snow_colour=(1.0, 0.84, 0.1, 0), rain_colour=(1.0, 0.2, 0.6, 0), sand_colour=(0.1, 0.8, 1.0, 1), pollen_colour=(0.4, 1.0, 0.3, 0)),
    _r("InkSky", "clear", "rain_heavy", sky_scatter=((0.06, 0.08, 0.2), (0.05, 0.06, 0.16)), sky_tint=((0.22, 0.22, 0.32), (0.09, 0.09, 0.15)),
       area1=(1, 1, 1, 0), area3=(1, 1, 1, 0), area4=(1, 1, 1, 0), types=(0, 0, 0, 0), cloud_shadow=1.0, contrast=(1.2, 1.2, 1.2, 1), stars=0.0,
       fog=0.02, fog_albedo=(70, 74, 100)),
    _r("ToxicSpores", "pollen", "pollen", pollen=0.76, pollen_colour=(0.36, 1.0, 0.1, 0), wind=0.2, sky_scatter=((0.5, 0.86, 0.4), (0.34, 0.8, 0.3)),
       sky_tint=((0.8, 1.0, 0.62), (0.22, 0.38, 0.14)), fog=0.12, fog_albedo=(164, 214, 104), fog_thickness=1.8,
       fog_glow=((0.0, 0.0, 0.0), (0.012, 0.04, 0.003))),
    _r("PurpleRain", "rain", "rain", rain=0.85, wind=0.35, rain_colour=(0.56, 0.12, 1.0, 0), sky_scatter=((0.56, 0.3, 1.0), (0.5, 0.16, 0.9)),
       sky_tint=((0.8, 0.6, 1.0), (0.3, 0.14, 0.46)), fog=0.05, fog_albedo=(190, 140, 250)),
    _r("EmeraldRain", "rain", "rain", rain=0.8, wind=0.3, rain_colour=(0.06, 0.9, 0.42, 0), sky_scatter=((0.2, 0.9, 0.6), (0.12, 0.7, 0.46)),
       sky_tint=((0.62, 1.0, 0.78), (0.14, 0.38, 0.26)), fog=0.05, fog_albedo=(140, 230, 180)),
    _r("MilkFog", "fog", "fog", fog=0.8, fog_falloff=0.006, fog_albedo=(248, 248, 252), fog_thickness=3.0, sky_tint=((1.0, 1.0, 1.0), (0.42, 0.42, 0.46)),
       gain=(1.06, 1.06, 1.06, 1)),
    _r("OrangeWorld", "clear", "dust", area1=(1, 1, 1, 0), area3=(1, 1, 1, 0), area4=(1, 1, 1, 0), types=(0, 0, 0, 0), sun_kelvin=2700,
       sky_scatter=((1.0, 0.44, 0.1), (0.8, 0.3, 0.08)), sky_tint=((1.0, 0.6, 0.26), (0.46, 0.22, 0.08)), fog=0.08, fog_albedo=(255, 156, 70),
       gain=(1.1, 1.0, 0.9, 1)),
    _r("MintMorning", "pollen", "pollen", pollen=0.3, pollen_colour=(0.6, 1.0, 0.86, 0), sky_scatter=((0.3, 0.86, 0.8), (0.26, 0.7, 0.7)),
       sky_tint=((0.86, 1.06, 0.98), (0.26, 0.42, 0.4)), fog=0.05, fog_albedo=(204, 250, 232), haze=(0.02, 0.006)),
    _r("BubblegumFog", "fog", "fog", fog=0.3, fog_falloff=0.01, fog_albedo=(255, 150, 206), fog_thickness=2.4, sky_tint=((1.0, 0.7, 0.9), (0.46, 0.22, 0.4)),
       sky_scatter=((0.9, 0.5, 0.86), (0.8, 0.34, 0.76)), fog_glow=((0.0, 0.0, 0.0), (0.05, 0.012, 0.036))),
    _r("Radioactive", "dust", "dust", sand=0.35, sand_colour=(0.6, 1.0, 0.04, 1), wind=0.4, sky_scatter=((0.7, 1.0, 0.1), (0.5, 0.9, 0.06)),
       sky_tint=((0.94, 1.0, 0.44), (0.32, 0.44, 0.08)), fog=0.08, fog_albedo=(206, 246, 70), dry_lightning=0.4,
       fog_glow=((0.0, 0.0, 0.0), (0.04, 0.07, 0.002))),
    _r("Ultraviolet", "clear", "fair", sky_scatter=((0.3, 0.1, 1.4), (0.3, 0.08, 1.3)), sky_tint=((0.6, 0.36, 1.3), (0.24, 0.1, 0.7)), sun_kelvin=16000,
       moon_colour=(150, 90, 255), stars=(0.5, 1.0), fog=0.04, fog_albedo=(136, 90, 255), fog_glow=((0.0, 0.0, 0.0), (0.016, 0.004, 0.07))),
    _r("CopperSky", "clear", "dust", area1=(0.7, 1, 1, 0), area3=(1, 1, 1, 0), area4=(0.9, 1, 1, 0), types=(0, 0, 0, 0), sun_kelvin=3400,
       sky_scatter=((0.72, 0.5, 0.36), (0.5, 0.34, 0.3)), sky_tint=((0.94, 0.7, 0.5), (0.36, 0.24, 0.18)), fog=0.04, fog_albedo=(222, 164, 118)),
    _r("SlagStorm", "rain", "rain_heavy", rain=1.0, wind=1.0, rain_colour=(0.36, 0.05, 0.62, 0), storm_lightning=1.0,
       sky_scatter=((0.4, 0.16, 0.7), (0.34, 0.1, 0.6)), sky_tint=((0.46, 0.3, 0.62), (0.18, 0.08, 0.28)), fog=0.12, fog_albedo=(126, 74, 170),
       fog_thickness=1.8, contrast=(1.1, 1.1, 1.1, 1)),
    _r("EridiumDust", "dust", "dust", sand=0.85, sand_colour=(0.56, 0.14, 0.9, 1), wind=0.7, sky_scatter=((0.56, 0.36, 0.9), (0.46, 0.2, 0.8)),
       sky_tint=((0.8, 0.64, 1.0), (0.28, 0.16, 0.44)), fog=0.06, fog_albedo=(190, 136, 240), fog_glow=((0.0, 0.0, 0.0), (0.03, 0.006, 0.05))),
    _r("RedSnow", "snow", "snow", snow=0.9, snow_colour=(0.8, 0.02, 0.02, 0), wind=0.3, sun_kelvin=5000, sky_tint=((0.96, 0.72, 0.72), (0.4, 0.16, 0.17)),
       fog=0.05, fog_albedo=(230, 170, 170)),
)

MOODS += (
    _r("Sepia", "clear", "pollen", saturation=(0.42, 0.36, 0.26, 1), gain=(1.12, 1.02, 0.86, 1), contrast=(1.05, 1.05, 1.05, 1), sun_kelvin=3600,
       sky_tint=((1.0, 0.9, 0.74), (0.4, 0.34, 0.26)), fog=0.03, fog_albedo=(226, 204, 168)),
    _r("SilentFilm", "clear", "fair", saturation=(0.0, 0.0, 0.0, 1), contrast=(1.4, 1.4, 1.4, 1), sky_tint=((0.9, 0.9, 0.9), (0.34, 0.34, 0.34)),
       fog=0.01, fog_albedo=(210, 210, 210)),
    _r("Western", "dust", "dust", sand=0.2, wind=0.4, is_storm=0.0, sun_kelvin=3900, sun_shafts=3.0, sky_scatter=((0.36, 0.56, 0.86), (0.3, 0.44, 0.8)),
       sky_tint=((1.0, 0.84, 0.62), (0.38, 0.3, 0.24)), fog=0.02, fog_albedo=(240, 204, 154), saturation=(0.86, 0.86, 0.8, 1),
       contrast=(1.12, 1.12, 1.12, 1)),
    _r("HorrorNight", "fog", "fog", fog=0.35, fog_falloff=0.012, fog_albedo=(104, 122, 118), fog_thickness=3.0, sky_tint=((0.42, 0.5, 0.48), (0.1, 0.14, 0.14)),
       sky_power=(0.6, 0.7), saturation=(0.5, 0.56, 0.54, 1), contrast=(1.16, 1.16, 1.16, 1), dry_lightning=0.25, wind=0.1),
    _r("Underwater", "clear", "fog", area1=(1, 1, 1, 0), area3=(1, 1, 1, 0), area4=(1, 1, 1, 0), types=(0, 0, 0, 0), sun_kelvin=12000, sun_shafts=10.0,
       sky_scatter=((0.06, 0.56, 0.8), (0.05, 0.4, 0.66)), sky_tint=((0.36, 0.86, 0.96), (0.08, 0.28, 0.38)), fog=0.3, fog_falloff=0.004,
       fog_albedo=(70, 176, 196), fog_thickness=2.4, wind=0.1, gain=(0.9, 1.02, 1.06, 1)),
    _r("IndianSummer", "pollen", "pollen", pollen=0.6, pollen_colour=(1.0, 0.42, 0.08, 0), sun_kelvin=3300, sun_shafts=4.0, wind=0.35,
       sky_tint=((1.0, 0.86, 0.68), (0.42, 0.33, 0.27)), fog=0.03, fog_albedo=(255, 210, 160), gain=(1.08, 1.0, 0.92, 1)),
    _r("FrostyMorning", "snow", "fair", snow=0.14, wind=0.1, is_storm=0.0, sun_kelvin=4600, sun_shafts=4.0, haze=(0.016, 0.004),
       sky_tint=((0.96, 0.95, 1.0), (0.3, 0.36, 0.48)), fog=0.04, fog_falloff=0.03, fog_albedo=(232, 236, 250)),
    _r("LowMist", "fog", "fair", is_storm=0.0, fog=0.5, fog_falloff=0.2, fog_albedo=(220, 226, 230), fog_thickness=1.6, sun_shafts=4.0, wind=0.1,
       sky_tint=((0.96, 0.97, 1.0), (0.34, 0.37, 0.44))),
    _r("CathedralLight", "clear", "rain", area1=(0.7, 1, 1, 0), area3=(1, 1, 1, 0), area4=(0.9, 1, 1, 0), types=(0, 0, 0, 0), sun_shafts=14.0,
       sun_kelvin=4400, cloud_shadow=0.8, fog=0.08, fog_falloff=0.01, fog_albedo=(244, 230, 206), fog_thickness=1.6,
       sky_tint=((0.8, 0.8, 0.86), (0.3, 0.31, 0.37))),
    _r("NeonRain", "rain", "rain", rain=0.8, wet=1.0, wind=0.25, rain_colour=(0.3, 0.9, 1.0, 0), sky_scatter=((0.7, 0.24, 0.9), (0.8, 0.12, 0.8)),
       sky_tint=((0.7, 0.6, 0.96), (0.4, 0.12, 0.42)), fog=0.09, fog_albedo=(120, 190, 255), fog_glow=((0.0, 0.0, 0.0), (0.05, 0.006, 0.05)),
       contrast=(1.12, 1.12, 1.12, 1)),
    _r("FadedPhoto", "pollen", "fair", pollen=0.1, saturation=(0.6, 0.58, 0.56, 1), gain=(1.12, 1.1, 1.1, 1), sun_kelvin=5400, haze=(0.03, 0.01),
       sky_tint=((1.0, 0.97, 0.92), (0.44, 0.42, 0.44)), fog=0.05, fog_albedo=(236, 230, 222)),
    _r("HardLight", "clear", "fair", contrast=(1.42, 1.42, 1.42, 1), haze=(0.001, 0.0005), fog=0.0008, fog_thickness=0.1, sun_kelvin=6000,
       sky_tint=((0.92, 0.95, 1.0), (0.3, 0.33, 0.44))),
    _r("HeatWave", "clear", "fair", sun_kelvin=4300, haze=(0.06, 0.01), exposure=(0.6, 0.3), sky_tint=((1.12, 1.0, 0.82), (0.42, 0.34, 0.3)), fog=0.05,
       fog_falloff=0.02, fog_albedo=(255, 238, 206), gain=(1.08, 1.03, 0.94, 1), wind=0.1),
    _r("Overcast", "clear", "rain", area1=(1, 1, 1, 0), area3=(1, 1, 1, 0), area4=(1, 1, 1, 0), types=(0, 0, 0, 0), cloud_shadow=1.0, sun_kelvin=7600,
       sky_tint=((0.76, 0.79, 0.84), (0.3, 0.32, 0.36)), fog=0.03, fog_albedo=(196, 202, 208), saturation=(0.9, 0.9, 0.9, 1), wind=0.3),
    _r("MoonlitSnow", "snow", "snow", snow=0.35, wind=0.1, moon_power=(1256.0, 420.0), moon_colour=(196, 216, 255), stars=(0.3, 0.8), sky_power=(1.0, 1.9),
       sky_tint=((0.86, 0.92, 1.0), (0.34, 0.42, 0.62)), exposure=(0.23, 0.45)),
    _r("FrontLine", "dust", "dust_heavy", sand=0.4, sand_colour=(0.3, 0.28, 0.25, 1), storm_lightning=1.2, dry_lightning=1.0, sun_kelvin=4800,
       fog=0.14, fog_albedo=(136, 130, 120), fog_thickness=1.8, sky_tint=((0.54, 0.5, 0.45), (0.22, 0.19, 0.17)),
       saturation=(0.55, 0.52, 0.5, 1), contrast=(1.15, 1.15, 1.15, 1)),
    _r("DreamSequence", "pollen", "pollen", pollen=0.4, fog=0.2, fog_falloff=0.008, fog_albedo=(252, 246, 255), fog_thickness=1.8, haze=(0.05, 0.02),
       exposure=(0.6, 0.5), saturation=(0.8, 0.78, 0.86, 1), sky_tint=((1.06, 1.0, 1.1), (0.56, 0.5, 0.7)), wind=0.1,
       fog_glow=((0.0, 0.0, 0.0), (0.04, 0.036, 0.06))),
    _r("NordicLight", "clear", "snow", area1=(0.3, 0.6, 0.6, 0), area3=(0.6, 0.8, 0.6, 0), area4=(0.6, 0.7, 0.6, 0), types=(0, 0, 0, 0), sun_kelvin=8600,
       sun_power=(2600.0, 25.12), sky_tint=((0.72, 0.84, 1.0), (0.24, 0.31, 0.46)), haze=(0.006, 0.002), fog=0.02, fog_albedo=(204, 220, 238),
       saturation=(0.86, 0.9, 0.94, 1), aurora=(0.1, 1.5)),
)

NEW = STORMS + SKIES + COLOURS + MOODS
ALL = (RESET, *CLASSICS, *NEW)


def values_of(recipe: Recipe) -> dict:
    """Everything the layer states: neutral values, the carrier's, the recipe's own."""
    return {**NEUTRAL, **CARRIERS[recipe.carrier], **recipe.values}
