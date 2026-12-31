"""Errors in a hook that runs every frame are logged once per kind, a few kinds per part of the mod, and the game goes on."""

from __future__ import annotations

import functools
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from mods_base import MODS_DIR
from unrealsdk import logging

NAME = "weather_time_ultra"

KINDS = 5                                         # so many different errors of one part are written: one with a number that changes would fill the disk
_written: dict[str, set[str]] = {}
problems: dict[str, str] = {}
"""What failed so far, by part of the mod: shown by the console command ``wtu``."""


_FOLDER = str(Path(MODS_DIR).parent)              # of the game


def without_the_folder(text: str) -> str:
    """People post these lines in public, and the way to the game folder may hold their name."""
    for way in (_FOLDER.replace("\\", "\\\\"), _FOLDER, Path(_FOLDER).as_posix()) if len(_FOLDER) > 3 else ():     # as Python writes it in errors, and as it is
        text = text.replace(way, "<game>")
    return text


def failed(part: str, error: BaseException) -> None:
    kind = without_the_folder(f"{part}: {type(error).__name__}: {error}")[:500]
    problems[part] = kind
    known = _written.setdefault(part, set())
    if kind not in known and len(known) < KINDS:
        known.add(kind)
        logging.error(f"[{NAME}] " + kind + "\n" + without_the_folder("".join(traceback.format_exception(error)))
                      + ("(whatever else goes wrong here is not written any more)" if len(known) == KINDS else ""))


def attempt(part: str, action: Callable[..., Any], *args: Any, otherwise: Any = None) -> Any:
    """Runs one part. If the game refuses it, the rest of the mod goes on: a broken weather must not stop the clock."""
    try:
        return action(*args)
    except Exception as error:  # noqa: BLE001 - that is the point
        failed(part, error)
        return otherwise


def guarded(function: Callable[..., Any]) -> Callable[..., Any]:
    """An error in a hook that runs every frame would fill the log: each kind is written once."""

    @functools.wraps(function)
    def run(*args: Any) -> Any:
        try:
            return function(*args)
        except Exception as error:  # noqa: BLE001 - the game must go on
            failed(function.__qualname__, error)
            return None

    return run
