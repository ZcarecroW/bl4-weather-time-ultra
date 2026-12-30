"""Taking the mod out without leaving anything behind.

What the mod ever puts on the disk are three files, all named here. In the save there is nothing of it: the game marks clock, weather and
skies as "transient" and writes only one word of its own, the part of the day it was last (docs/how-it-works.md, "What stays behind").
"""

from __future__ import annotations

from pathlib import Path

OWN_NAMES = frozenset({"weather_time_ultra.json", "weather_time_ultra.sdkmod", "WeatherTimeUltra_999_P.pak"})


def own_package(code: str) -> Path | None:
    """The .sdkmod this code was loaded from. None for an unpacked folder: that belongs to somebody who works on the mod."""
    archive = Path(code).parent.parent
    return archive if archive.suffix.lower() == ".sdkmod" and archive.is_file() else None


def traces(settings_file: Path | None, code: str, weather_files: list[Path]) -> list[Path]:
    """Every file of this mod that exists right now."""
    found = [settings_file, own_package(code), *weather_files]
    return [file for file in found if file is not None and file.is_file()]


def delete(files: list[Path]) -> list[Path]:
    """Deletes them, and says which are still there: the game holds the weather file open until it is closed. Touches nothing whose
    name is not one of the three."""
    left = []
    for file in files:
        try:
            if file.name not in OWN_NAMES:
                raise PermissionError(file.name)
            file.unlink(missing_ok=True)
        except OSError:
            left.append(file)
    return left
