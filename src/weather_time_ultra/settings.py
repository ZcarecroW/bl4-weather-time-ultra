"""Settings and what survives a restart. The visible options appear in the SDK's mod menu; the mod's own window changes the same ones."""

from __future__ import annotations

import json
import math
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from mods_base import BoolOption, DropdownOption, GroupedOption, HiddenOption, NestedOption, SliderOption, SpinnerOption

from . import catalog, lottery
from .stories import THEMES
from .texts import NAMES

LANGUAGES = ["Auto", "English", "Deutsch"]
MESSAGES = ["My own actions", "Also stories", "None"]
CLOCKS = {"The game's clock": "game", "Own speed": "speed", "Real clock of this PC": "real", "Loop between two times": "loop"}
SKIPS = {"Nothing": "none", "The night": "night", "The day": "day"}
QUIET = {"always": 1, "balanced": 17, "rare": 50}

language = SpinnerOption("Language", "Auto", LANGUAGES, True, description="Language of the window and the messages / Sprache des Fensters.")
messages = SpinnerOption("Messages", MESSAGES[0], MESSAGES, True, description="Short texts on the screen.")
resume = BoolOption("Continue after a restart", True, description="Frozen time, weather, story and lottery go on where you left the game.")
carry = BoolOption("The day goes on", True, description="The game keeps only morning, day, evening or night and begins it anew with every start "
                   "and every map: whoever plays for less than an hour never sees a night. On: the clock goes on where it stood.")
world_logic = BoolOption("World logic", True, description="Weather fits the region: a storm is rain in the Fadefields, snow in the Terminus "
                         "Range and dust in the Carcadia Burn. Off: any weather anywhere, DLC maps too (those need the weather file).")
fade = SliderOption("Change of weather (seconds)", 20, 2, 120, 1, description="How long a weather that you choose takes to arrive.")
minutes = SliderOption("Keep a chosen weather (minutes)", 0, 0, 180, 5, description="0 = until you choose something else.")
weather = DropdownOption("Weather", NAMES[next(iter(catalog.LOOKS))][0], [NAMES[name][0] for name in catalog.LOOKS],
                         description="Choose here, then press the button below.")

freeze = BoolOption("Freeze time", False, description="Time stands still for everybody in the session.")
hour = SliderOption("Time of day", 12.0, 0.0, 24.0, 0.25, False, description="Choose here, then press the button below.")
clock = SpinnerOption("Clock", next(iter(CLOCKS)), list(CLOCKS), True, description="What time does while it is not frozen.")
day_speed = SliderOption("Speed of the day", 1.0, 0.0, 60.0, 0.1, False, description="Clock 'Own speed': 1 = as in the game, 0 = stands.")
night_speed = SliderOption("Speed of the night", 1.0, 0.0, 60.0, 0.1, False, description="Clock 'Own speed': 1 = as in the game, 0 = stands.")
skip = SpinnerOption("Leave out", next(iter(SKIPS)), list(SKIPS), True, description="Jump over the night or the day.")
loop_from = SliderOption("Loop from", 18.0, 0.0, 24.0, 0.25, False, description="Clock 'Loop': time runs from here ...")
loop_to = SliderOption("Loop to", 21.0, 0.0, 24.0, 0.25, False, description="... to here and back again, without a jump.")
loop_speed = SliderOption("Speed of the loop", 1.0, 0.1, 60.0, 0.1, False)
scrub = SliderOption("Rewind and fast forward (hours per second)", 1.5, 0.25, 6.0, 0.25, False)

stories_on = BoolOption("Weather stories", True, description="Every now and then the sky tells a story of its own.")
quiet = SliderOption("Quiet time between stories (minutes)", QUIET["balanced"], 0, 90, 1, description="On average. 1 = nearly always a story, "
                     "17 = balanced, 50 = rare.")
themes = {theme: BoolOption(f"Stories: {title}", True) for theme, title in zip(THEMES, ("Nature", "Dread", "Cosmic", "Madness"), strict=True)}
lottery_on = BoolOption("Weather lottery", False, description="Random weather with your own chances.")
lottery_order = BoolOption("Lottery as a playlist", False, description="No draw: the weathers come one after another, in the order in which "
                           "you gave them tickets. Two tickets = twice as long.")
lottery_from = SliderOption("Lottery: at least (minutes)", 5, 1, 120, 1)
lottery_to = SliderOption("Lottery: at most (minutes)", 15, 1, 120, 1)

state = HiddenOption("state", {})
tickets = HiddenOption("lottery_tickets", dict(lottery.DEFAULT))
favourites = HiddenOption("favourites", ["clear", "heavy_rain", "aurora", "golden_hour"])
regions = HiddenOption("regions", {})             # climate -> look, for the open world

greeted = HiddenOption("greeted", False)

HIDDEN = (state, tickets, favourites, regions, greeted)


def groups(buttons: dict[str, Any]) -> list[Any]:
    return [
        GroupedOption("Weather", [weather, buttons["apply"], buttons["free"], fade, minutes, world_logic]),
        GroupedOption("Time", [freeze, hour, buttons["time"], carry, clock, day_speed, night_speed, skip, loop_from, loop_to, loop_speed, scrub]),
        GroupedOption("Stories", [stories_on, quiet, *themes.values(), buttons["story"], buttons["story_end"]]),
        GroupedOption("Lottery", [lottery_on, lottery_order, lottery_from, lottery_to]),
        GroupedOption("General", [language, messages, resume]),
        NestedOption("Remove the mod", [buttons["remove"]], description="Takes everything of this mod out of the game: weather and clock go "
                     "back, the settings and the mod itself are deleted. There is nothing of it in your save."),
        *HIDDEN,
    ]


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
    if file is None:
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
        fresh.unlink(missing_ok=True)


def number(option: Any) -> float:
    """A slider's value inside its limits: the settings file can be edited by hand."""
    value = option.value
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        value = option.default_value
    return min(max(float(value), float(option.min_value)), float(option.max_value))


def ticket_counts() -> dict[str, int]:
    saved = tickets.value if isinstance(tickets.value, dict) else {}
    return {name: min(lottery.MOST, max(0, int(count))) for name, count in saved.items()
            if name in catalog.LOOKS and isinstance(count, (int, float)) and not isinstance(count, bool) and math.isfinite(count)}


def favourite(place: int) -> str:
    saved = favourites.value if isinstance(favourites.value, list) else []
    name = saved[place] if place < len(saved) else None
    return name if isinstance(name, str) and name in catalog.LOOKS else "clear"


def region_looks() -> dict[str, str]:
    saved = regions.value if isinstance(regions.value, dict) else {}
    return {climate: name for climate, name in saved.items() if climate in catalog.OPEN_CLIMATES and isinstance(name, str) and name in catalog.LOOKS}


def told_themes() -> set[str]:
    return {theme for theme, option in themes.items() if option.value}
