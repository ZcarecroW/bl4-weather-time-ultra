"""Weather & Time Ultra: weather and time of day for the whole co-op session of Borderlands 4.

Only the host needs the mod. Time and vanilla weathers reach every player through the game itself; the brand-new weathers need the
optional weather file on each PC that should draw them, everybody else sees the closest vanilla weather.
"""

from __future__ import annotations

import time
from typing import Any

import unrealsdk
from mods_base import ButtonOption, EInputEvent, build_mod, get_pc, hook, keybind
from unrealsdk.hooks import Type
from unrealsdk.unreal import BoundFunction, UObject, WrappedStruct

from . import canvas, settings
from .director import Director
from .helpers import guarded
from .texts import NAMES
from .window import Window

__version__: str
FRAME = 1.0 / 60.0                                # the hook runs several times per frame


def notice(text: str) -> None:
    if window.is_open:
        window.say(text)
        return
    pc = get_pc(possibly_loading=True)
    if pc is not None and pc.Pawn is not None:
        canvas.notice(pc, text, 3.5)


director = Director(notice)
window = Window(director)


class _Turn:
    next_at = 0.0
    key_was_down = True                           # a key that is still held from opening does not close the window


# --- keys: only the window has one by default ----------------------------------------------------------------------------------------
@keybind("Open the window", "F7", description="Weather, stories, lottery and time.")
def open_window() -> None:
    if director.ready:
        _Turn.key_was_down = True
        window.open(get_pc(), time.perf_counter())
    else:
        notice(director.status())


def _wish(action: Any) -> Any:
    """Everything the player asks for happens in the next turn, after the mod has looked at the world."""
    return lambda *_: director.wishes.append(action)


def _held(pc: Any, key: str | None) -> bool:
    return bool(key) and bool(pc.IsInputKeyDown(unrealsdk.make_struct("Key", KeyName=key)))


def _scrub(way: int) -> Any:
    def change(event: EInputEvent) -> None:
        if event == EInputEvent.IE_Pressed:
            director.clock.scrub = way
        elif event == EInputEvent.IE_Released:
            director.clock.scrub = 0
    return change


SCRUB_KEYS = [
    keybind("Rewind time (hold)", None, _scrub(-1), event_filter=None),
    keybind("Fast forward time (hold)", None, _scrub(1), event_filter=None),
]
KEYS = [
    open_window,
    keybind("Freeze time / let it run", None, _wish(lambda: director.toggle_freeze())),
    *SCRUB_KEYS,
    keybind("Day / night", None, _wish(lambda: director.day_or_night())),
    keybind("Next weather", None, _wish(lambda: director.step_through(1))),
    keybind("Previous weather", None, _wish(lambda: director.step_through(-1))),
    keybind("Surprise me", None, _wish(lambda: director.surprise())),
    keybind("The game's own weather", None, _wish(lambda: director.free())),
    keybind("Tell a story", None, _wish(lambda: director.tell(None))),
    *(keybind(f"Favourite {place + 1}", None, _wish(lambda place=place: director.choose(settings.favourite(place)))) for place in range(4)),
    *(keybind(f"Save as favourite {place + 1}", None, _wish(lambda place=place: remember(place))) for place in range(4)),
]


def remember(place: int) -> None:
    look = director.look or director.ruling
    if look not in NAMES:
        return
    chosen = [settings.favourite(i) for i in range(4)]
    chosen[place] = look
    settings.favourites.value = chosen
    settings.favourites.save()
    director.say(f"{place + 1}: {director.name(look)}")


# --- the SDK's mod menu --------------------------------------------------------------------------------------------------------------
def _chosen_weather() -> None:
    name = next((look for look, titles in NAMES.items() if titles[0] == settings.weather.value), "clear")
    director.choose(name)


BUTTONS = {
    "apply": ButtonOption("Use this weather", on_press=_wish(_chosen_weather)),
    "free": ButtonOption("The game's own weather", on_press=_wish(lambda: director.free())),
    "time": ButtonOption("Set this time", on_press=_wish(lambda: director.set_hour(settings.number(settings.hour)))),
    "story": ButtonOption("Tell a story now", on_press=_wish(lambda: director.tell(None))),
    "story_end": ButtonOption("End the story", on_press=_wish(lambda: director.end_story())),
}


# --- the turn ------------------------------------------------------------------------------------------------------------------------
@hook("/Script/Engine.CameraModifier:BlueprintModifyCamera", Type.POST)
@guarded
def every_frame(_obj: UObject, _args: WrappedStruct, _ret: Any, _func: BoundFunction) -> None:
    now = time.perf_counter()
    if now < _Turn.next_at:
        return
    _Turn.next_at = now + FRAME
    canvas.notice_tick()
    if director.clock.scrub and not window.is_open:
        # a menu that opens meanwhile swallows the release of the key: look whether it is still held
        pc = get_pc(possibly_loading=True)
        if pc is None or not any(_held(pc, bind.key) for bind in SCRUB_KEYS):
            director.clock.scrub = 0
    director.tick(now)
    if window.is_open:
        pc = get_pc(possibly_loading=True)
        if pc is None:
            return
        # the SDK's own keys rest while the mouse cursor shows, so the window reads its key itself
        down = _held(pc, open_window.key) or _held(pc, "Escape")
        window.tick(pc, now, down and not _Turn.key_was_down)
        _Turn.key_was_down = down


def on_enable() -> None:
    director.start()


def on_disable() -> None:
    window.close()
    canvas.clear_notice()
    director.stop()


mod = build_mod(options=settings.groups(BUTTONS), keybinds=KEYS, hooks=[every_frame], commands=[], on_enable=on_enable, on_disable=on_disable)
