"""Draws every new weather from its real numbers, to judge it with the eye before anybody plays it.

    python -I pack/look.py --toolkit "C:/path/to/BL4 Modding Skills" [--only Aurora,Noir] [--times 700,2607,4700,5970] [--base Grasslands_Default_Cycle]
                           [--old recipes.py] [--out build/look.html]

Puts each weather over a base sky of the open world, the way the game does it, and hands the values of some moments of the day to a small sky renderer
(look.html beside this file): light scattered in the air as Unreal's SkyAtmosphere does it, height fog, two lights, exposure with the game's limits, all
in the game's own units of light. Clouds, stars and northern lights are only hints. It is a drawing, not the game: good for "too dark", "nobody can see
that by day", "these two look the same", no proof of anything."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_pack  # noqa: E402
import recipes  # noqa: E402
from make_likeness import curves, value_at  # noqa: E402

# what the renderer wants -> (name in the game, value when nobody states it)
WANTS = {
    "ray": ("SkyAtmosphere_RayleighScattering", (0.175, 0.409, 1.0)), "rayS": ("SkyAtmosphere_RayleighScatteringScale", 0.0331),
    "rayH": ("SkyAtmosphere_RayleighExponentialDistribution", 8.0), "mie": ("SkyAtmosphere_MieScattering", (1.0, 1.0, 1.0)),
    "mieS": ("SkyAtmosphere_MieScatteringScale", 0.004), "mieA": ("SkyAtmosphere_MieAbsorption", (1.0, 1.0, 1.0)), "mieAS": ("SkyAtmosphere_MieAbsorptionScale", 0.00044),
    "mieG": ("SkyAtmosphere_MieAnisotropy", 0.8), "mieH": ("SkyAtmosphere_MieExponentialDistribution", 1.2), "oz": ("SkyAtmosphere_OtherAbsorption", (0.345, 1.0, 0.045)),
    "ozS": ("SkyAtmosphere_OtherAbsorptionScale", 0.0019), "ozT": ("SkyAtmosphere_OtherTentDistribution.TipAltitude", 25.0), "ozW": ("SkyAtmosphere_OtherTentDistribution.Width", 15.0),
    "atmo": ("SkyAtmosphere_AtmosphereHeight", 60.0), "ms": ("SkyAtmosphere_MultiScatteringFactor", 1.0), "tint": ("SkyAtmosphere_SkyLuminanceFactor", (1.0, 1.0, 1.0)),
    "ground": ("SkyAtmosphere_GroundAlbedo", (170.0, 170.0, 170.0)),
    "sunE": ("SunLight_Intensity", 9000.0), "sunK": ("SunLight_Temperature", 6500.0), "sunC": ("SunLight_LightColor", (255.0, 255.0, 255.0)), "sunA": ("SunLight_LightSourceAngle", 0.54),
    "shafts": ("SunLight_VolumetricScatteringIntensity", 1.0), "disk": ("SunLight_AtmosphereSunDiskColorScale", (1.0, 1.0, 1.0)), "bloom": ("SunLight_BloomScale", 0.0),
    "moonE": ("MoonLight_Intensity", 0.0), "moonC": ("MoonLight_LightColor", (255.0, 255.0, 255.0)), "moonA": ("MoonLight_LightSourceAngle", 0.5),
    "rot": ("_SunlightRotation", 90.0), "off": ("_SunlightZenithOffset", -45.0), "mrot": ("_MoonlightRotation", 43.0), "moff": ("_MoonlightZenithOffset", 42.0),
    "fogD": ("ExponentialHeightFog_FogDensity", 0.02), "fogF": ("ExponentialHeightFog_FogHeightFalloff", 0.2), "fogMax": ("ExponentialHeightFog_FogMaxOpacity", 1.0),
    "fog2D": ("ExponentialHeightFog_SecondFogData.FogDensity", 0.0), "fog2F": ("ExponentialHeightFog_SecondFogData.FogHeightFalloff", 0.2),
    "fogS": ("ExponentialHeightFog_StartDistance", 21000.0), "fog2O": ("ExponentialHeightFog_SecondFogData.FogHeightOffset", 70000.0),
    "glow": ("ExponentialHeightFog_FogInscatteringLuminance", (0.0, 0.0, 0.0)), "halo": ("ExponentialHeightFog_DirectionalInscatteringLuminance", (0.0, 0.0, 0.0)),
    "haloW": ("ExponentialHeightFog_DirectionalInscatteringExponent", 4.0), "amb": ("ExponentialHeightFog_SkyAtmosphereAmbientContributionColorScale", (1.0, 1.0, 1.0)),
    "alb": ("ExponentialHeightFog_VolumetricFogAlbedo", (255.0, 255.0, 255.0)), "thick": ("ExponentialHeightFog_VolumetricFogExtinctionScale", 1.0),
    "volG": ("ExponentialHeightFog_VolumetricFogScatteringDistribution", 0.2), "shine": ("ExponentialHeightFog_VolumetricFogEmissive", (0.0, 0.0, 0.0)),
    "volD": ("ExponentialHeightFog_VolumetricFogDistance", 6000.0),
    "skyI": ("SkyLight_Intensity", 1.0), "skyC": ("SkyLight_LightColor", (255.0, 255.0, 255.0)), "low": ("SkyLight_LowerHemisphereColor", (0.0, 0.0, 0.0)),
    "bias": ("PostProcess_Settings.AutoExposureBias", 0.0), "evMax": ("PostProcess_Settings.AutoExposureMaxBrightness", 9.25),
    "evMin": ("PostProcess_Settings.AutoExposureMinBrightness", 0.0), "sat": ("PostProcess_Settings.ColorSaturation", (1.0, 1.0, 1.0)),
    "con": ("PostProcess_Settings.ColorContrast", (1.0, 1.0, 1.0)), "gain": ("PostProcess_Settings.ColorGain", (1.0, 1.0, 1.0)),
    "cloudL": ("VolumetricCloud_LayerBottomAltitude", 2.0), "cloudH": ("VolumetricCloud_LayerHeight", 4.0), "shadow": ("SunLight_CloudShadowStrength", 0.5),
    "cloudC": ("SunLight_CloudScatteredLuminanceScale", (1.0, 1.0, 1.0)),
    "stars": ("Star Brightness", 0.3), "sphere": ("Skybox_SkySphereBrightness", 2.0), "aurora": ("Skybox_AuroraGeneralBrightness", 0.5), "elpis": ("Elpis Emissive Intensity", 1.0),
    "rain": ("Rain_Intensity", 0.0), "snow": ("Snow Intensity", 0.0), "sand": ("Sand Storm Intensity", 0.0), "pollen": ("Pollen_Intensity", 0.0),
    "rainC": ("Rain_BaseColorMult", (0.7, 0.7, 0.7)), "snowC": ("Snow_BaseColorMult", (0.86, 0.86, 0.86)), "sandC": ("Sand_BaseColorMult", (0.594, 0.513, 0.39)),
    "pollenC": ("Pollen_BaseColorMult", (1.0, 1.0, 1.0)), "bolt": ("Lightning_Intensity_Storm", 0.0), "dry": ("Lightning_Intensity_Dry", 0.0),
}
# how much of the sky a type of cloud covers, and how dark it is: read off the values of the game's own weathers, a guess
COVER = {"empty": 0.0, "fair": 0.38, "pollen": 0.42, "fog": 0.6, "rain_light": 0.72, "rain": 0.86, "rain_heavy": 1.0, "snow": 0.8, "snow_heavy": 1.0, "dust": 0.75, "dust_heavy": 1.0, "dust_light": 0.5, "desert": 0.35, "desert_fog": 0.6,
         "poison": 0.75, "crater": 0.8, "peaks": 0.4, "snow_light": 0.6, "blood": 0.7, "city": 0.45}


def direction(turn: float, tilt: float) -> tuple[float, float, float]:
    """The sun goes along an arc from east (0 degrees) to west (180); the arc leans to the side."""
    a, b = math.radians(turn), math.radians(tilt)
    return math.cos(a), math.sin(a) * math.sin(b), math.sin(a) * math.cos(b)


def warmth(kelvin: float) -> tuple[float, float, float]:
    """Colour of light of this temperature, as bright as white."""
    t = min(max(kelvin, 1000.0), 15000.0) / 100.0
    red = 1.0 if t <= 66 else 1.292936 * (t - 60) ** -0.1332047592
    green = 0.39008157876 * math.log(t) - 0.63184144378 if t <= 66 else 1.129890861 * (t - 60) ** -0.0755148492
    blue = 1.0 if t >= 66 else 0.0 if t <= 19 else 0.54320678911 * math.log(t - 10) - 1.19625408914
    parts = [min(max(part, 0.0), 1.0) ** 2.2 for part in (red, green, blue)]
    bright = 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    return tuple(part / bright for part in parts)


def moment(base: dict, layer: dict, at: float, clouds: str) -> dict:
    values = {}
    for short, (name, usual) in WANTS.items():
        points = layer.get(name) or base.get(name)
        value = value_at(points, at) if points else usual
        if isinstance(usual, tuple) and not isinstance(value, tuple):
            value = (float(value or 0.0),) * 3
        values[short] = [float(f"{part:.5g}") for part in value[:3]] if isinstance(value, tuple) else float(f"{float(value):.5g}")
    values["sun"], values["moon"] = direction(values["rot"], values["off"]), direction(values["mrot"], values["moff"])
    warm = points and True if (points := layer.get("SunLight_bUseTemperature") or base.get("SunLight_bUseTemperature")) else False
    white = [(part / 255.0) ** 2.2 for part in values["sunC"]]
    values["sunC"] = [a * b for a, b in zip(white, warmth(values["sunK"]) if warm or "SunLight_Temperature" in layer else (1.0, 1.0, 1.0))]
    for name in ("moonC", "alb", "ground", "skyC"):
        values[name] = [(part / 255.0) ** 2.2 for part in values[name]]
    bare = layer.get("Cloudscape_WeatherArea03") == {None: (0.0, 0.0, 0.0)} == layer.get("Cloudscape_WeatherArea04")
    values["cover"] = 0.08 if bare else COVER.get(clouds, 0.7)
    return values


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--toolkit", type=Path, default=os.environ.get("BL4_TOOLKIT"), required="BL4_TOOLKIT" not in os.environ)
    ask.add_argument("--only", default="")
    ask.add_argument("--times", default="700,2607,4700,5970")
    ask.add_argument("--base", default="Grasslands_Default_Cycle")
    ask.add_argument("--old", type=Path, help="another recipes.py, to compare")
    ask.add_argument("--out", type=Path, default=HERE.parent / "build" / "look.html")
    wish = ask.parse_args()
    book = recipes
    if wish.old:
        spec = importlib.util.spec_from_file_location("old_recipes", wish.old)
        book = importlib.util.module_from_spec(spec)
        sys.modules["old_recipes"] = book
        spec.loader.exec_module(book)
        build_pack.recipes = book
    sky = build_pack.sky_record(Path(wish.toolkit), "ToD_World_P")
    ids = dict.fromkeys((*recipes.SCALARS.values(), *recipes.VECTORS.values()), {})          # nobody asks for them here
    base = curves(next(item for item in sky["baselayers"] if item["layername"] == wish.base))
    times, only = [float(part) for part in wish.times.split(",")], {"WTU_" + name for name in wish.only.split(",") if name}
    tiles = [{"name": "(the game's own)", "at": at, "v": moment(base, {}, at, "fair")} for at in times] if not only else []
    for recipe in book.ALL:
        if not only or recipe.name in only:
            layer = curves(build_pack.layer(recipe, ids, build_pack.DAY_LENGTH))
            tiles += [{"name": recipe.name[4:], "at": at, "v": moment(base, layer, at, recipe.clouds)} for at in times]
    page = (HERE / "look.html").read_text(encoding="utf-8").replace("/*TILES*/[]", json.dumps(tiles, separators=(",", ":"))).replace("/*ROW*/4", str(len(times)))
    wish.out.parent.mkdir(parents=True, exist_ok=True)
    wish.out.write_text(page, encoding="utf-8", newline="\n")
    print(f"{wish.out}: {len(tiles)} pictures")


if __name__ == "__main__":
    main()
