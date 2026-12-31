"""Taking the mod out without leaving anything behind.

What the mod ever puts on the disk is named here: three files, and for the blink of an eye a fourth one (settings.save_in_one_piece). In the save there is nothing of it: the game marks clock, weather and
skies as "transient" and writes only one word of its own, the part of the day it was last (docs/how-it-works.md, "What stays behind").
"""

from __future__ import annotations

from pathlib import Path

OWN_NAMES = frozenset({"weather_time_ultra.json", "weather_time_ultra.new", "weather_time_ultra.sdkmod", "WeatherTimeUltra_999_P.pak"})


def own_package(code: str) -> Path | None:
    """The .sdkmod this code was loaded from. None for an unpacked folder: that belongs to somebody who works on the mod."""
    archive = Path(code).parent.parent
    return archive if archive.suffix.lower() == ".sdkmod" and archive.is_file() else None


def unpacked(code: str) -> str:
    """The name of the folder when the mod is not a .sdkmod: nobody deletes that but the player, and as long as it is there the mod comes back."""
    folder = Path(code).parent
    return "" if folder.parent.suffix.lower() == ".sdkmod" else f"{folder.parent.name}/{folder.name}"


def traces(settings_file: Path | None, code: str, weather_files: list[Path]) -> list[Path]:
    """Every file of this mod that exists right now."""
    half_written = settings_file.with_suffix(".new") if settings_file is not None else None
    found = [settings_file, half_written, own_package(code), *weather_files]
    return [file for file in found if file is not None and file.is_file()]


def delete(files: list[Path]) -> list[Path]:
    """Deletes them, and says which are still there: the game holds the weather file open until it is closed. Touches nothing whose
    name is not one of ours."""
    left = []
    for file in files:
        try:
            if file.name not in OWN_NAMES:
                raise PermissionError(file.name)
            file.unlink(missing_ok=True)
        except OSError:
            left.append(file)
    return left
