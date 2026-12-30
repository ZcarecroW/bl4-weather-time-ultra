"""Errors in a hook that runs every frame are logged once per kind, and the game goes on."""

from __future__ import annotations

import functools
import traceback
from collections.abc import Callable
from typing import Any

from unrealsdk import logging

NAME = "weather_time_ultra"

_seen_errors: set[str] = set()


def guarded(function: Callable[..., Any]) -> Callable[..., Any]:
    """An error in a hook that runs every frame would fill the log: each kind is written once."""

    @functools.wraps(function)
    def run(*args: Any) -> Any:
        try:
            return function(*args)
        except Exception as error:  # noqa: BLE001 - the game must go on
            kind = f"{function.__qualname__}: {type(error).__name__}: {error}"
            if kind not in _seen_errors:
                _seen_errors.add(kind)
                logging.error(f"[{NAME}] " + "".join(traceback.format_exception(error)))
            return None

    return run
