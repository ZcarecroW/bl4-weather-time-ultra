"""Old settings in a new version: once per start, before the SDK reads the settings file, and only when something in it does not fit.

Whoever updates the mod keeps the settings file of the version before. The SDK reads it like this: an option it does not find keeps its default,
a choice that does not exist any more too, a file with one wrong comma is thrown away as a whole, and all of that without a word. So this
file reads first, and writes what this version understands:

- ``STEPS``: what a version has changed about the meaning of a setting, in order. The file says how many of them it has behind it ("format").
  Whoever renames a setting, moves its limits or its choices adds a step here; tests/test_carry_over.py starts with the settings of every
  version there ever was.
- Everything else goes by name and kind, whatever the version: an option that has moved to another group, a number outside of its limits, "true"
  as a word, a choice in other letters. What cannot be saved is left out and gets its default.
- A damaged file (a crash, a slip while editing by hand): what can still be read of it counts, name by name.
- A file that is right but that the SDK cannot read: with the three bytes that some editors put before the text, or with letters that are not ASCII.

The file is replaced in one step, so nothing is lost when the game dies meanwhile. No second file stays behind.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Collection, Iterable, Iterator
from pathlib import Path
from typing import Any

from mods_base import ButtonOption

from .stories import finite

BIGGEST = 200_000                                 # bytes; a real one has less than 10,000
KNOWN = "format"                                  # the option that holds the number of steps

type Saved = dict[str, Any]                       # name of the option -> value, whatever group it stood in


def _no_quiet_time(saved: Saved) -> str:
    """0.16.0: "0 minutes between stories" became a switch of its own."""
    minutes = _number(saved.get("Quiet time between stories (minutes)"))
    if minutes is None or minutes >= 1:
        return ""
    del saved["Quiet time between stories (minutes)"]
    saved["Quiet stretches between stories"] = False
    return "0 quiet minutes are now the switch for quiet stretches: off"


STEPS: tuple[Callable[[Saved], str], ...] = (_no_quiet_time,)
FORMAT = len(STEPS)


# --- reading -------------------------------------------------------------------------------------------------------------------------------
def _piece_by_piece(text: str, names: Iterable[str]) -> Saved:
    """A file that is not whole: every name we know is looked for by itself, and the value behind it counts if it is complete. Names of options and
    keys appear nowhere else in the file."""
    found: Saved = {}
    decoder = json.JSONDecoder()
    for name in names:
        word, at = json.dumps(name), -1
        for _ in range(3):                        # so often at most, or a file made for it could keep us busy
            if (at := text.find(word, at + 1)) < 0:
                break
            behind = text[at + len(word):at + len(word) + 40].lstrip()
            if not behind.startswith(":"):
                continue
            begin = text.index(":", at + len(word)) + 1
            begin += len(text[begin:begin + 40]) - len(text[begin:begin + 40].lstrip())
            try:
                value, end = decoder.raw_decode(text, begin)
            except (ValueError, RecursionError):
                continue
            if text[end:end + 1].strip() in (",", "}", "]") or text[end:end + 1].isspace():            # else a number may have lost its last digits
                found[name] = value
                break
    return found


def read(file: Path, names: Iterable[str]) -> tuple[Saved, bool, bool] | None:
    """The content, whether the file is whole, and whether the SDK can read it as it is: it takes no mark at the beginning, and letters that are not
    ASCII for others. None: there is no file, or nothing in it."""
    try:
        with file.open("rb") as opened:
            raw = opened.read(BIGGEST + 1)
    except OSError:
        return None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):                                  # "UTF-16" in Notepad
        text = raw.decode("utf-16", errors="replace")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:                # "ANSI", or a cut in the middle of a letter
            text = raw.decode("cp1252", errors="replace")
    try:
        whole = json.loads(text)
    except (ValueError, RecursionError):
        found = _piece_by_piece(text, names)
        return (found, False, False) if found else None
    return (whole, True, raw.isascii()) if isinstance(whole, dict) and len(raw) <= BIGGEST else None


# --- fitting -------------------------------------------------------------------------------------------------------------------------------
def leaves(options: Iterable[Any], path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Any]]:
    """Every option that keeps a value, and the groups around it."""
    for option in options:
        if (inside := getattr(option, "children", None)) is not None:
            yield from leaves(inside, (*path, option.identifier))
        elif not isinstance(option, ButtonOption):
            yield path, option


def _gather(tree: Any, names: Collection[str], found: Saved) -> Saved:
    for name, value in tree.items() if isinstance(tree, dict) else ():
        if name in names:
            found.setdefault(name, value)
        else:
            _gather(value, names, found)
    return found


def _at_home(tree: Any, path: tuple[str, ...], name: str) -> Any:
    """The value in the group where this version keeps it, or nothing."""
    for group in path:
        tree = tree.get(group) if isinstance(tree, dict) else None
    return tree.get(name, ...) if isinstance(tree, dict) else ...


def _without_empty_groups(tree: Saved, names: frozenset[str]) -> Saved:
    """The SDK also saves a group in which there are only buttons."""
    return {name: value if name in names or not isinstance(value, dict) else _without_empty_groups(value, names)
            for name, value in tree.items() if name in names or value != {}}


def _number(value: Any) -> float | None:
    if isinstance(value, str):
        try:
            value = float(value.strip().replace(",", "."))
        except ValueError:
            return None
    return finite(value)


def fit(option: Any, value: Any) -> Any:
    """The value as this option can have it, or None."""
    if (choices := getattr(option, "choices", None)) is not None:
        said = str(value).strip().casefold()
        return next((choice for choice in choices if choice == value), None) or next((choice for choice in choices if choice.casefold() == said), None)
    if hasattr(option, "min_value"):
        if (number := _number(value)) is None:
            return None
        number = min(max(number, float(option.min_value)), float(option.max_value))
        return round(number) if option.is_integer else number
    usual = option.default_value
    if isinstance(usual, bool):
        if isinstance(value, str):
            return {"true": True, "on": True, "yes": True, "1": True, "false": False, "off": False, "no": False, "0": False}.get(value.strip().casefold())
        return bool(value) if isinstance(value, (bool, int, float)) else None
    if isinstance(usual, int):
        return value if isinstance(value, int) and not isinstance(value, bool) else None
    return value if isinstance(value, type(usual)) else None                 # lists and tables are looked at piece by piece where they are used


def bring_up_to_date(content: Saved, whole: bool, options: Iterable[Any], keys: Iterable[str]) -> tuple[Saved, list[str]]:
    """What the file should hold for this version, and what had to be done for it (for the log). ``content`` of a damaged file: name -> value."""
    wanted, keys = list(leaves(options)), frozenset(keys)
    names = frozenset(option.identifier for _path, option in wanted)
    if whole:
        saved = {option.identifier: value for path, option in wanted if (value := _at_home(content.get("options"), path, option.identifier)) is not ...}
        saved |= {name: value for name, value in _gather(content.get("options"), names, {}).items() if name not in saved}
        binds, said = _gather(content.get("keybinds"), keys, {}), []
    else:
        saved, binds = ({name: value for name, value in content.items() if name in known} for known in (names, keys))
        lost = sorted(names - set(saved) - {KNOWN})
        said = ["the file was damaged: what could be read of it counts" + (f", not found: {', '.join(lost)}" if lost else "")]

    done = finite(saved.get(KNOWN))
    for step in STEPS[max(0, int(done)) if done is not None else 0:]:
        said += [text] if (text := step(saved)) else []
    saved[KNOWN] = FORMAT

    fitting: Saved = {}
    for path, option in wanted:
        name = option.identifier
        if name not in saved:
            continue
        value = fit(option, saved[name])
        if value != saved[name] or type(value) is not type(saved[name]) and not isinstance(value, float):
            said.append(f"{name}: {str(saved[name])[:40]!r} is now {'the default' if value is None else repr(value)}")
        if value is not None:
            place = fitting
            for group in path:
                place = place.setdefault(group, {})
            place[name] = value

    result: Saved = {"options": fitting}
    said += [f"key for {name}: {str(key)[:40]!r} is no name of a key, so it has the usual one" for name, key in sorted(binds.items()) if key is not None and not is_key(key)]
    if binds := {name: key for name, key in binds.items() if key is None or is_key(key)}:
        result["keybinds"] = binds
    if whole and "enabled" in content:
        result["enabled"] = bool(content["enabled"])
    elif not whole:                               # it stands at the end, and is what a crash takes first
        result["enabled"] = on if isinstance(on := content.get("enabled"), bool) else True
    return result, said


def is_key(name: Any) -> bool:
    """Whether this can be the name of a key. The game keeps every name it ever hears for good, and stops at one that is too long."""
    return isinstance(name, str) and 0 < len(name) <= 64 and name.isprintable()


# --- the whole way --------------------------------------------------------------------------------------------------------------------------
def write(file: Path, content: Saved) -> bool:
    fresh = file.with_suffix(".new")
    try:
        fresh.write_text(json.dumps(content, indent=4), encoding="utf-8")
        os.replace(fresh, file)
        return True
    except OSError:                               # held by a virus scanner, or made read-only by the player
        try:
            fresh.unlink(missing_ok=True)
        except OSError:
            pass                                  # it goes with the mod (leaving.py)
        return False


def carry_over(file: Path | None, options: Iterable[Any], keys: Iterable[str]) -> tuple[list[str], Saved | None]:
    """Before the SDK reads the file. What had to be done, and, only when the file could not be written, what the SDK will not know: ``options`` (name ->
    value), ``keybinds`` and ``enabled``."""
    options, keys = list(options), list(keys)
    names = frozenset(option.identifier for _path, option in leaves(options))
    if file is None or (found := read(file, (*names, *keys, "enabled"))) is None:
        return [], None
    content, whole, plain = found
    result, said = bring_up_to_date(content, whole, options, keys)
    if whole and plain and _without_empty_groups(result, names) == _without_empty_groups(content, names):
        return [], None
    if write(file, result):
        return said, None
    return [*said, "the settings file cannot be written: what it says counts only until the game ends"], {**result, "options": _gather(result["options"], names, {})}
