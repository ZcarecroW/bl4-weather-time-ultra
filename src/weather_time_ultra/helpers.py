"""Errors in a hook that runs every frame are logged once per kind, and the game goes on."""

from __future__ import annotations

import functools
import traceback
from collections.abc import Callable
from typing import Any

from unrealsdk import logging

NAME = "weather_time_ultra"

_seen_errors: set[str] = set()
problems: dict[str, str] = {}
"""What failed so far, by part of the mod: shown by the console command ``wtu``."""


def failed(part: str, error: BaseException) -> None:
    kind = f"{part}: {type(error).__name__}: {error}"
    problems[part] = kind
    if kind not in _seen_errors:
        _seen_errors.add(kind)
        logging.error(f"[{NAME}] " + kind + "\n" + "".join(traceback.format_exception(error)))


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
