"""Settings and what survives a restart. Set in the mod's own window; the SDK keeps and writes them."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from mods_base import BoolOption, GroupedOption, HiddenOption, NestedOption, SliderOption, SpinnerOption

from . import carry_over, catalog, lottery
from .stories import THEMES, finite
from .story_book import BOOK
from .words import LANGUAGES

AUTO, REMOVE = "Auto", "Remove the mod"
MESSAGES = ["My own actions", "Also stories", "None"]
CLOCKS = {"The game's clock": "game", "Own speed": "speed", "Real clock of this PC": "real", "Loop between two times": "loop"}
SKIPS = {"Nothing": "none", "The night": "night", "The day": "day"}

# In the SDK's mod menu only things that stand for themselves. Everything else excludes something else at times, and there nobody can be
# asked about it: it is set in the mod's window, and hidden here. The names stay as they were, so nobody loses his settings.
language = SpinnerOption("Language", AUTO, [AUTO, *LANGUAGES.values()], True, description="Auto = the language of the game.")
messages = SpinnerOption("Messages", MESSAGES[0], MESSAGES, True, description="Short texts on the screen.")
ask_first = BoolOption("Ask before other settings change", True)
resume = BoolOption("Continue after a restart", True)


def _hidden(kind: Any, name: str, value: Any, *rest: Any) -> Any:
    return kind(name, value, *rest, is_hidden=True)


carry = _hidden(BoolOption, "The day goes on", True)
world_logic = _hidden(BoolOption, "World logic", True)
fade = _hidden(SliderOption, "Change of weather (seconds)", 20, 2, 120, 1)
settle = _hidden(SliderOption, "Snow and sand settle on the ground (seconds)", 45, 0, 180, 5)
minutes = _hidden(SliderOption, "Keep a chosen weather (minutes)", 0, 0, 180, 5)
freeze = _hidden(BoolOption, "Freeze time", False)
clock = _hidden(SpinnerOption, "Clock", next(iter(CLOCKS)), list(CLOCKS), True)
day_speed = _hidden(SliderOption, "Speed of the day", 1.0, 0.0, 60.0, 0.1, False)
night_speed = _hidden(SliderOption, "Speed of the night", 1.0, 0.0, 60.0, 0.1, False)
skip = _hidden(SpinnerOption, "Leave out", next(iter(SKIPS)), list(SKIPS), True)
loop_from = _hidden(SliderOption, "Loop from", 18.0, 0.0, 24.0, 0.25, False)
loop_to = _hidden(SliderOption, "Loop to", 21.0, 0.0, 24.0, 0.25, False)
loop_speed = _hidden(SliderOption, "Speed of the loop", 1.0, 0.1, 60.0, 0.1, False)
scrub = _hidden(SliderOption, "Rewind and fast forward (hours per second)", 1.5, 0.25, 6.0, 0.25, False)
stories_on = _hidden(BoolOption, "Weather stories", True)
quiet_on = _hidden(BoolOption, "Quiet stretches between stories", True)
quiet = _hidden(SliderOption, "Quiet time between stories (minutes)", 17, 1, 90, 1)                      # none at all: the switch above
stay = _hidden(SliderOption, "Stories: each weather stays (minutes)", 3.0, 0.5, 15.0, 0.5, False)
similar = _hidden(BoolOption, "Similar sky for friends without the weather file", True)
veil = _hidden(BoolOption, "Colour veil for friends without the weather file", False)
story_clock = _hidden(BoolOption, "Stories follow the clock", False)
themes = {theme: _hidden(BoolOption, f"Stories: {title}", True) for theme, title in zip(THEMES, ("Nature", "Dread", "Cosmic", "Madness"), strict=True)}
lottery_on = _hidden(BoolOption, "Weather lottery", False)
lottery_order = _hidden(BoolOption, "Lottery as a playlist", False)
lottery_from = _hidden(SliderOption, "Lottery: at least (minutes)", 5, 1, 120, 1)
lottery_to = _hidden(SliderOption, "Lottery: at most (minutes)", 15, 1, 120, 1)

state = HiddenOption("state", {})
tickets = HiddenOption("lottery_tickets", dict(lottery.DEFAULT))
favourites = HiddenOption("favourites", ["clear", "heavy_rain", "aurora", "golden_hour"])
regions = HiddenOption("regions", {})             # climate -> look, for the open world
stories_off = HiddenOption("stories_off", [])     # single stories that may not begin by themselves; so those of a later version are on
greeted = HiddenOption("greeted", False)
format_number = HiddenOption(carry_over.KNOWN, carry_over.FORMAT)     # how the values above are meant: see carry_over.py

HIDDEN = (state, tickets, favourites, regions, stories_off, greeted, format_number)
SHOWN = (language, messages, ask_first, resume, carry, world_logic, similar, veil, fade, settle, minutes, freeze, clock, day_speed, night_speed, skip, loop_from, loop_to,
         loop_speed, scrub, stories_on, quiet_on, quiet, stay, story_clock, *themes.values(), lottery_on, lottery_order, lottery_from, lottery_to, tickets, favourites,
         regions, stories_off)
# option -> key of its words; its name in the menu, in the player's language, comes from there
SPOKEN = {"Language": "language", "Messages": "messages", "Ask before other settings change": "ask", "Continue after a restart": "resume"}


def groups(buttons: dict[str, Any]) -> list[Any]:
    return [
        GroupedOption("Weather", [fade, settle, minutes, world_logic, similar, veil], is_hidden=True),
        GroupedOption("Time", [freeze, carry, clock, day_speed, night_speed, skip, loop_from, loop_to, loop_speed, scrub], is_hidden=True),
        GroupedOption("Stories", [stories_on, quiet_on, quiet, stay, story_clock, *themes.values()], is_hidden=True),
        GroupedOption("Lottery", [lottery_on, lottery_order, lottery_from, lottery_to], is_hidden=True),
        GroupedOption("General", [buttons["where"], language, messages, ask_first, resume, buttons["reset"]], display_name="Weather & Time Ultra"),
        NestedOption(REMOVE, [buttons["remove"]]),
        *HIDDEN,
    ]


def put(option: Any, value: Any) -> None:
    """A setting changed by the player: written at once."""
    if option.value != value:
        option.value = value
        state.save()


def clock_mode() -> str:
    return CLOCKS.get(clock.value, "game")


def skip_part() -> str:
    return SKIPS.get(skip.value, "none")


def readable(file: Path) -> bool:
    """Whether the SDK can take the settings from this file. If not, it goes on with the defaults and without a word, and the mod stays off."""
    try:
        return isinstance(json.loads(file.read_text(encoding="utf-8")), dict)
    except (OSError, ValueError):
        return False


def save_in_one_piece(mod: Any, plain: Callable[[], None]) -> None:
    """The SDK empties the settings file and then fills it again (``plain``): a game that dies in this moment takes all settings along.
    So it gets a new file to write to, and the finished one takes the place of the old one in a single step."""
    file = mod.settings_file
    if file is None or file.suffix == ".new":     # the second: it is being written right now
        return
    fresh = file.with_suffix(".new")
    mod.settings_file = fresh
    try:
        plain()
        os.replace(fresh, file)
    except OSError:                               # for example a virus scanner that holds the file: then the SDK's own way
        mod.settings_file = file
        plain()
    finally:
        mod.settings_file = file
        try:
            fresh.unlink(missing_ok=True)
        except OSError:
            pass                                  # it goes with the mod (leaving.py)


_checked: dict[int, tuple[Any, float]] = {}      # a slider (they stay as long as the mod) -> its value, and what came of that


def number(option: Any) -> float:
    """A slider's value inside its limits: the settings file can be edited by hand. Asked many times a second, and it hardly ever changes."""
    if (known := _checked.get(id(option))) is not None and known[0] is option.value:
        return known[1]
    value = finite(option.value)
    fitting = min(max(float(option.default_value) if value is None else value, float(option.min_value)), float(option.max_value))
    _checked[id(option)] = option.value, fitting
    return fitting


def ticket_counts() -> dict[str, int]:
    saved = tickets.value if isinstance(tickets.value, dict) else {}
    return {name: min(lottery.MOST, max(0, int(number))) for name, count in saved.items()
            if name in catalog.LOOKS and (number := finite(count)) is not None}


def favourite(place: int) -> str:
    saved = favourites.value if isinstance(favourites.value, list) else []
    name = saved[place] if place < len(saved) else None
    return name if isinstance(name, str) and name in catalog.LOOKS else "clear"


def region_looks() -> dict[str, str]:
    saved = regions.value if isinstance(regions.value, dict) else {}
    return {climate: name for climate, name in saved.items() if climate in catalog.OPEN_CLIMATES and isinstance(name, str) and name in catalog.LOOKS}


def told_themes() -> set[str]:
    return {theme for theme, option in themes.items() if option.value}


def silent() -> set[str]:
    """The stories the player has switched off one by one."""
    saved = stories_off.value if isinstance(stories_off.value, list) else []
    return {name for name in saved if isinstance(name, str) and name in BOOK}


def silence(names: Iterable[str]) -> None:
    """From now on exactly these are switched off."""
    put(stories_off, sorted(names))


def told_stories(theme: str = "") -> set[str]:
    """Every story that may begin by itself, of this kind or of all: its kind is on, and so is the story."""
    kinds, off = told_themes(), silent()
    return {name for name, story in BOOK.items() if story.theme in kinds and name not in off and theme in ("", story.theme)}
