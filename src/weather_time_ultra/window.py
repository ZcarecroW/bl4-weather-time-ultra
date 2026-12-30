"""The mod's window: a control centre with tabs, a time bar that is always there, and a line that says what is going on.

Drawn with UMG widgets, no pak needed. Over each drawn box lies an invisible check box: a click stays ticked until the next look, so
none is lost while the game stutters. (Buttons only know "pressed now", and IsHovered is not reliable in this game: it only colours.)
After each click the window is described anew from the settings, so it can never show something else than what is set; the widgets stay,
and the game is only told what changed (canvas.Stage).

Asking a widget costs about a hundredth of a millisecond, and there are up to 90 buttons. So each frame asks only its share of them,
all of them once in LOOK_OVER seconds, and the one below the mouse at once.

Works with the mouse, the arrow keys and a controller. The game goes on meanwhile; its keys are blocked as long as the window is open.
It closes one look after its key was let go, or the game would still see that key and open the pause menu.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import unrealsdk
from unrealsdk.unreal import BoundFunction, WeakPointer

from . import settings as s
from .canvas import Part, Stage, clear_notice, library, release_input
from .catalog import GROUPS, LOOKS, OPEN_CLIMATES, SKIES, WORLD, resolve
from .daytime import MOMENTS, clock_text, fraction_of, hour_of, is_night
from .director import HOLD, Director
from .helpers import attempt
from .lottery import DEFAULT, MOST, chance
from .stories import THEMES
from .story_book import BOOK

X, Y, WIDTH, HEIGHT = 260.0, 84.0, 1400.0, 912.0
PAD = 22.0
TABS = ("weather", "stories", "lottery", "time", "settings")
IDLE_SECONDS = 300.0
KEYS = ("W A S D E F G Q R T V X Z C I J K M Tab Escape SpaceBar LeftShift LeftControl One Two Three Four End LeftMouseButton "
        "RightMouseButton MiddleMouseButton MouseScrollUp MouseScrollDown Up Down Left Right Enter Gamepad_DPad_Up Gamepad_DPad_Down "
        "Gamepad_DPad_Left Gamepad_DPad_Right Gamepad_FaceButton_Bottom Gamepad_FaceButton_Right Gamepad_FaceButton_Left "
        "Gamepad_FaceButton_Top Gamepad_LeftShoulder Gamepad_RightShoulder Gamepad_LeftTrigger Gamepad_RightTrigger "
        "Gamepad_LeftThumbstick Gamepad_RightThumbstick Gamepad_Special_Right").split()
# what the window itself listens to: (direction x, y) by key
ARROWS = {"Up": (0, -1), "Down": (0, 1), "Left": (-1, 0), "Right": (1, 0), "Gamepad_DPad_Up": (0, -1), "Gamepad_DPad_Down": (0, 1),
          "Gamepad_DPad_Left": (-1, 0), "Gamepad_DPad_Right": (1, 0)}
PRESS = ("Enter", "Gamepad_FaceButton_Bottom")
TAB_KEYS = {"Gamepad_LeftShoulder": -1, "Gamepad_RightShoulder": 1}
CLOSE_KEYS = ("Escape", "Gamepad_FaceButton_Right")
BAR_X, BAR_W = X + 190, 760.0                     # the time bar
LET_GO = 0.3                                      # seconds without a move of the slider: the sun was let go
LOOK_OVER = 0.12                                  # seconds until every button has been asked once
KEYS_EVERY = 0.03                                 # seconds between two looks at the keys
Rgb = tuple[float, float, float]
PANEL, FIELD, FIELD_HOT = (0.035, 0.05, 0.075), (0.10, 0.14, 0.19), (0.19, 0.26, 0.34)
AMBER, AMBER_HOT, INK = (0.95, 0.66, 0.16), (1.0, 0.78, 0.34), (0.05, 0.04, 0.02)
WHITE, GREY, DIM = (0.93, 0.95, 0.97), (0.62, 0.68, 0.74), (0.40, 0.45, 0.50)
EVERYONE, FILE, DLC = (0.20, 0.78, 0.68), (0.66, 0.44, 0.98), (0.45, 0.62, 0.95)
THEME_TINT = {"nature": (0.36, 0.76, 0.38), "dread": (0.80, 0.24, 0.22), "cosmic": (0.50, 0.46, 0.98), "madness": (0.98, 0.48, 0.80)}
CLIMATE_KEY = {"grass": "grass", "snow": "snow_region", "desert": "desert", "crater": "crater_region"}
SPEEDS = (0, 0.1, 0.25, 0.5, 1, 2, 4, 8, 15, 30, 60)


@dataclass
class _Button:
    widget: Part                                  # called, it gives the widget; None while it is still being built
    box: Part
    fill: Rgb
    hot: Rgb
    action: Callable[[], None] | None = None
    hold: int = 0                                 # -1, 1: works as long as it is pressed
    label: str = ""
    centre: tuple[float, float] = (0.0, 0.0)


class _LetGo:
    """True one look after a key was pressed and let go. A key that is still held from opening the window does not count."""

    def __init__(self) -> None:
        self.stage = "held"                       # held, ready, pressed, released

    def __call__(self, down: bool) -> bool:
        if self.stage == "released" and not down:
            self.stage = "ready"
            return True
        if down:
            self.stage = "held" if self.stage == "held" else "pressed"
        elif self.stage in ("held", "pressed"):
            self.stage = "ready" if self.stage == "held" else "released"
        return False


class Window:
    def __init__(self, director: Director, take_out: Callable[[], None]) -> None:
        self.d = director
        self.take_out = take_out                  # removes the whole mod
        self._sure = False                        # the button for it was pressed once
        self.tab = "weather"
        self.region = ""                          # climate the weather tiles apply to, empty = everywhere
        self.overlay: Stage | None = None
        self.buttons: list[_Button] = []
        self.pc = WeakPointer()
        self.had_cursor = False
        self._pressed: _Button | None = None
        self._hot: _Button | None = None
        self._chosen: tuple[float, float] | None = None              # place of the button chosen by arrow keys or controller
        self._down: set[str] = set()
        self._closers: dict[str, _LetGo] = {}
        self._shown_hour = 0.0
        self._dragged_at: float | None = None
        self._used_at = self._drawn_at = 0.0
        self._live: dict[str, Part] = {}
        self._drawn_state: tuple[Any, ...] = ()
        self._parts: list[Part] = []              # the sheet that is being described
        self._asked_up_to, self._last, self._keys_at = 0, 0.0, 0.0
        self._keys = WeakPointer()
        self._number = 0
        self._said, self._said_until = "", 0.0
        self._asked = False

    @property
    def is_open(self) -> bool:
        return self.overlay is not None

    # --- open and close ---------------------------------------------------------------------------------------------------------------
    def toggle(self, pc: Any, now: float) -> None:
        self.close() if self.is_open else self.open(pc, now)

    def open(self, pc: Any, now: float, keys: tuple[str | None, ...] = ()) -> None:
        """``keys``: what opened it and closes it again, besides Escape."""
        if self.is_open or pc is None or pc.Pawn is None:
            return
        self.pc, self.had_cursor = WeakPointer(pc), bool(pc.bShowMouseCursor)
        self._used_at, self._chosen, self._down = now, None, set(ARROWS) | set(PRESS) | set(TAB_KEYS)
        self._closers = {key: _LetGo() for key in (*keys, *CLOSE_KEYS) if key}
        clear_notice()
        try:
            self._draw(pc)
            pc.SetIgnoreLookInput(True)           # counters: exactly one False each on closing
            pc.SetIgnoreMoveInput(True)
            self._take_mouse(pc)
        except Exception:
            self.close()
            raise
        attempt("block the keys", self._block, pc, KEYS)

    def _take_mouse(self, pc: Any) -> None:
        """The mouse for the window, the keyboard stays with the game: only then its keys can be read (canvas.control)."""
        lib = library("WidgetBlueprintLibrary")
        pc.bShowMouseCursor = True
        lib.SetInputMode_GameAndUIEx(pc, None, 0, False, False)
        lib.SetFocusToGameViewport()

    def close(self) -> None:
        """Every step on its own: whatever the game refuses, the player gets the rest of his input back."""
        if self.overlay is None:
            return
        attempt("remove the window", self.overlay.remove)
        self._forget()
        if (pc := self.pc()) is None:
            return
        attempt("free the keys", self._block, pc, ())
        attempt("free the view", pc.SetIgnoreLookInput, False)
        attempt("free the feet", pc.SetIgnoreMoveInput, False)
        if not self.had_cursor:
            pc.bShowMouseCursor = False
        attempt("free the mouse", release_input, pc, self.had_cursor)

    def _forget(self) -> None:
        self.overlay, self.buttons, self._pressed, self._hot, self._live = None, [], None, None, {}
        self._dragged_at = None
        self.d.clock.scrub = 0
        self.d.drag(None)

    def _block(self, pc: Any, keys: tuple[str, ...] | list[str]) -> None:
        """Keeps the keys from the game while the window is open: an input context that swallows them."""
        face = unrealsdk.find_class("EnhancedInputSubsystemInterface")
        subsystem = unrealsdk.find_class("SubsystemBlueprintLibrary").ClassDefaultObject.GetLocalPlayerSubSystemFromPlayerController(
            pc, unrealsdk.find_class("EnhancedInputLocalPlayerSubsystem"))
        if subsystem is None:
            return
        options = unrealsdk.make_struct("ModifyContextOptions", bIgnoreAllPressedKeysUntilRelease=False, bForceImmediately=True,
                                        bNotifyUserSettings=False)
        if (old := self._keys()) is not None:
            BoundFunction(face._find("RemoveMappingContext"), subsystem)(old, options)
        self._keys = WeakPointer()
        if not keys:
            return
        self._number += 1
        context = unrealsdk.construct_object("InputMappingContext", subsystem, f"wtu_keys_{self._number}")
        nothing = unrealsdk.construct_object("InputAction", context, "wtu_nothing")
        for name in keys:
            context.MapKey(nothing, unrealsdk.make_struct("Key", KeyName=name))
        BoundFunction(face._find("AddMappingContext"), subsystem)(context, 100000, options)
        self._keys = WeakPointer(context)

    def say(self, text: str) -> None:
        """A message while the window is open: it takes the place of the status line for a moment."""
        self._said, self._said_until = text, self._used_at + 5.0

    # --- every frame while open -------------------------------------------------------------------------------------------------------
    def tick(self, pc: Any, now: float, held: Callable[[str], bool]) -> None:
        """``held(key)``: whether the key is down now."""
        if self.overlay is None:
            return
        if (owner := self.pc()) is None or owner._get_address() != pc._get_address() or self.overlay.root is None:
            self._forget()                        # new map: the widgets went with the old controller
            self._keys = WeakPointer()
            release_input(pc, bool(pc.bShowMouseCursor))
            return
        passed, self._last = min(max(now - self._last, 0.0), LOOK_OVER), now
        if look := now >= self._keys_at:
            self._keys_at = now + KEYS_EVERY
            if any([let_go(held(key)) for key, let_go in self._closers.items()]) or now - self._used_at > IDLE_SECONDS:
                self.close()
                return
        if self.overlay.busy:                     # clicks wait: a ticked box stays ticked
            try:
                self.overlay.work()
            except Exception:
                self.close()
                raise
            return
        if look and self._listen(pc, now, held) or self._mouse(pc, now, passed):
            return
        self._sun(now)
        if now - self._drawn_at > 0.2:
            self._drawn_at = now
            if not pc.bShowMouseCursor:           # lost, for example by switching to another program
                self._take_mouse(pc)
            self._draw(pc) if self._state() != self._drawn_state else self._refresh()

    def _do(self, pc: Any, action: Callable[[], None], now: float) -> None:
        self._used_at = now
        asked, self._sure = self._sure, False     # any other click takes the question back
        self._asked = asked
        attempt("a click", action)
        if self.is_open:
            self._draw(pc)

    def _share(self, passed: float) -> list[_Button]:
        """The buttons whose turn it is, and the one that is lit."""
        count = min(len(self.buttons), math.ceil(len(self.buttons) * passed / LOOK_OVER))
        first, self._asked_up_to = self._asked_up_to, (self._asked_up_to + count) % max(len(self.buttons), 1)
        share = [self.buttons[(first + i) % len(self.buttons)] for i in range(count)]
        return share if self._hot is None or self._hot in share else [self._hot, *share]

    def _mouse(self, pc: Any, now: float, passed: float) -> bool:
        """True after a click: the buttons are new then."""
        below = None
        for button in self._share(passed):
            if (widget := button.widget()) is None:
                continue
            if not button.hold and widget.IsChecked():
                widget.SetIsChecked(False)
                self._chosen = None
                if button.action is not None:
                    self._do(pc, button.action, now)
                    return True
            if below is None and self._chosen is None and widget.IsHovered():
                below = button
        pressed = next((b for b in self.buttons if b.hold and (w := b.widget()) is not None and w.IsPressed()), None)
        if pressed is not self._pressed:
            self._pressed, self._used_at = pressed, now
            self.d.clock.scrub = pressed.hold if pressed is not None else 0
        if self._chosen is None:                  # a button that lost the mouse goes dark; the next one is lit when its turn comes
            self._light(below, now)
        return False

    def _light(self, hot: _Button | None, now: float) -> None:
        if hot is self._hot or self.overlay is None:
            return
        for button in (self._hot, hot):
            if button is not None:
                self.overlay.dress(button.box, button.hot if button is hot else button.fill)
        self._hot, self._used_at = hot, now

    # --- arrow keys and controller ----------------------------------------------------------------------------------------------------
    def _listen(self, pc: Any, now: float, held: Callable[[str], bool]) -> bool:
        """True when something was pressed that drew the window anew."""
        down = {key for key in (*ARROWS, *PRESS, *TAB_KEYS) if held(key)}
        new_keys, self._down = down - self._down, down
        for key in new_keys & set(TAB_KEYS):
            self.tab = TABS[(TABS.index(self.tab) + TAB_KEYS[key]) % len(TABS)]
            self._chosen = None
            self._do(pc, lambda: None, now)
            return True
        for key in new_keys & set(ARROWS):
            self._move(*ARROWS[key], now)
        chosen = self._at_choice()
        if chosen is None:
            return False
        if chosen.hold:
            if self._pressed is None:
                self.d.clock.scrub = chosen.hold if down & set(PRESS) else 0
        elif new_keys & set(PRESS) and chosen.action is not None:
            self._do(pc, chosen.action, now)
            return True
        return False

    def _at_choice(self) -> _Button | None:
        if self._chosen is None or not self.buttons:
            return None
        x, y = self._chosen
        return min(self.buttons, key=lambda b: abs(b.centre[0] - x) + abs(b.centre[1] - y))

    def _move(self, dx: int, dy: int, now: float) -> None:
        """The nearest button in this direction. Sideways counts three times, so a row or a column is followed first."""
        here = self._at_choice()
        if here is None:
            best = next((b for b in self.buttons if b.label == self.d.t("tab_" + self.tab)), self.buttons[0])
        else:
            def way(button: _Button) -> tuple[float, float]:
                x, y = button.centre[0] - here.centre[0], button.centre[1] - here.centre[1]
                return x * dx + y * dy, abs(x * dy) + abs(y * dx)
            ahead = [b for b in self.buttons if way(b)[0] > 4]
            if not ahead:
                return
            best = min(ahead, key=lambda b: way(b)[0] + 3 * way(b)[1])
        self._chosen, self._used_at = best.centre, now
        self._light(best, now)

    # --- the sun on the time bar ------------------------------------------------------------------------------------------------------
    def _sun(self, now: float) -> None:
        """The slider over the time bar: the player moves it, the sun follows at once."""
        if (slider := self._live["slider"]()) is None:
            return
        value = float(slider.GetValue())
        if abs(value - self._shown_hour) > 0.02:
            self._shown_hour, self._dragged_at, self._used_at = value, now, now
            self.d.drag(value)
        elif self._dragged_at is not None and now - self._dragged_at > LET_GO:
            self._dragged_at = None
            self.d.drag(None)

    def _refresh(self) -> None:
        """What changes by itself: clock, marker, status line."""
        assert self.overlay is not None
        fraction = self.d.world.time if self.d.ready else None
        for name, value in (("clock", clock_text(fraction) if fraction is not None else "--:--"), ("status", self._status())):
            self.overlay.dress(self._live[name], text=value)
        if fraction is not None:
            hour = hour_of(fraction)
            self.overlay.move(self._live["marker"], BAR_X + hour / 24.0 * BAR_W - 3)
            if self._dragged_at is None and (slider := self._live["slider"]()) is not None:
                slider.SetValue(hour)
                self._shown_hour = float(slider.GetValue())

    # --- building blocks --------------------------------------------------------------------------------------------------------------
    def _button(self, x: float, y: float, w: float, h: float, label: str, action: Callable[[], None] | None, *, on: bool = False,
                size: int = 17, stripe: Rgb | None = None, faint: bool = False, hold: int = 0, fill: Rgb | None = None) -> None:
        fill = AMBER if on else fill or FIELD
        box = self._box(x, y, w, h, fill)
        if stripe is not None:
            self._box(x, y, 5, h, stripe, 3)
        if label:
            left = 14 if stripe is not None else 10
            self._text(x + left, y + (h - size * 1.45) / 2, w - left - 4, size * 1.5, label, size, INK if on else DIM if faint else WHITE)
        if action is None and not hold:
            return
        control = self._add(Part("Button" if hold else "CheckBox", 5, x, y, w, h))
        self.buttons.append(_Button(control, box, fill, AMBER_HOT if on else FIELD_HOT, action, hold, label, (x + w / 2, y + h / 2)))

    def _add(self, part: Part) -> Part:
        self._parts.append(part)
        return part

    def _box(self, x: float, y: float, w: float, h: float, tint: tuple[float, ...], layer: int = 2) -> Part:
        return self._add(Part("Border", layer, x, y, w, h, tint))

    def _text(self, x: float, y: float, w: float, h: float, value: str, size: int, tint: Rgb) -> Part:
        return self._add(Part("TextBlock", 4, x, y, w, h, tint, value, size))

    def _label(self, x: float, y: float, w: float, value: str, size: int = 16, tint: Rgb = GREY) -> Part:
        return self._text(x, y, w, size * 1.5, value, size, tint)

    def _set(self, option: Any, value: Any) -> Callable[[], None]:
        def run() -> None:
            option.value = value
            s.state.save()
        return run

    def _switch(self, x: float, y: float, w: float, label: str, option: Any) -> None:
        self._button(x, y, w, 40, f"{label}: {self.d.t('on' if option.value else 'off')}", self._set(option, not option.value), on=bool(option.value))

    def _stepper(self, x: float, y: float, label: str, option: Any, values: Any, show: Callable[[float], str] = lambda v: f"{v:g}") -> None:
        now = s.number(option)
        lower = [v for v in values if v < now - 1e-6]
        higher = [v for v in values if v > now + 1e-6]
        self._label(x, y + 8, 470, label, 17, WHITE)
        self._button(x + 480, y, 44, 38, "-", self._set(option, max(lower)) if lower else None, faint=not lower)
        self._button(x + 528, y, 92, 38, show(now), None)
        self._button(x + 624, y, 44, 38, "+", self._set(option, min(higher)) if higher else None, faint=not higher)

    # --- the window -------------------------------------------------------------------------------------------------------------------
    def _draw(self, pc: Any) -> None:
        if self.overlay is None:
            self.overlay, self._shown_hour = Stage(pc, 1000), 0.0            # a new slider stands at 0
        lit, self._drawn_state = self._hot.centre if self._hot is not None else None, self._state()
        self.buttons, self._pressed, self._hot, self._asked_up_to = [], None, None, 0
        t = self.d.t
        self._parts = frame = []
        self._box(X, Y, WIDTH, HEIGHT, (*PANEL, 0.95), 1)
        self._time_bar()
        for i, tab in enumerate(TABS):
            self._button(X + PAD + i * 230, Y + 110, 222, 42, t("tab_" + tab), lambda tab=tab: setattr(self, "tab", tab), on=tab == self.tab, size=18)
        self._button(X + WIDTH - PAD - 180, Y + 110, 180, 42, t("close"), self.close, size=18)
        self._live["status"] = self._label(X + PAD, Y + HEIGHT - 38, WIDTH - 2 * PAD, self._status(), 18, AMBER)
        self._parts = content = []
        getattr(self, "_tab_" + self.tab)(X + PAD, Y + 168)
        self.overlay.present(frame, self.tab, content)
        self._refresh()
        chosen = self._at_choice() or next((b for b in self.buttons if b.centre == lit), None)
        self._light(chosen, self._used_at)

    def _state(self) -> tuple[Any, ...]:
        """What the tiles show and what changes without a click: a story begins, the lottery draws, the host walks into another region."""
        d = self.d
        return d.ready, d.mode, d.ruling, d.place, d.file, d.teller.story if d.teller.telling else None, s.freeze.value, s.lottery_on.value

    def _status(self) -> str:
        return self._said if self._drawn_at < self._said_until else self.d.status()

    def _time_bar(self) -> None:
        t = self.d.t
        now = self.d.world.time if self.d.ready else None
        self._live["clock"] = self._text(X + PAD, Y + 14, 150, 56, clock_text(now) if now is not None else "--:--", 38, AMBER)
        for half in range(48):
            night = is_night(fraction_of(half / 2 + 0.25))
            light = 0.0 if night else math.sin(math.pi * (half / 2 + 0.25 - 5.4) / 14.9)
            tint = (0.07, 0.09, 0.20) if night else (0.28 + 0.42 * light, 0.26 + 0.42 * light, 0.34 + 0.38 * light)
            self._box(BAR_X + half * BAR_W / 48, Y + 24, BAR_W / 48 - 1, 34, tint)
        for hour in range(0, 25, 6):
            self._label(BAR_X - 8 + hour / 24 * BAR_W, Y + 60, 40, f"{hour}", 13)
        self._live["slider"] = self._add(Part("Slider", 7, BAR_X, Y + 18, BAR_W, 46, size=24))        # the marker shows the time
        self._live["marker"] = self._box(BAR_X + (hour_of(now) / 24.0 * BAR_W - 3 if now is not None else 0), Y + 18, 6, 46, AMBER, 6)
        frozen = bool(s.freeze.value)
        self._button(X + 968, Y + 20, 130, 42, t("frozen" if frozen else "freeze"), self.d.toggle_freeze, on=frozen)
        self._button(X + 1106, Y + 20, 132, 42, t("rewind"), None, hold=-1)
        self._button(X + 1246, Y + 20, 132, 42, t("forward"), None, hold=1)

    # --- weather
    def _tab_weather(self, x: float, y: float) -> None:
        d, t = self.d, self.d.t
        self._label(x, y + 9, 100, t("where"))
        for i, climate in enumerate(("", *OPEN_CLIMATES)):
            chosen = s.region_looks()
            mark = " *" if climate and climate in chosen else ""
            self._button(x + 100 + i * 142, y, 136, 36, (t(CLIMATE_KEY[climate]) if climate else t("everywhere")) + mark,
                         lambda climate=climate: setattr(self, "region", climate), on=climate == self.region, size=15)
        self._button(x + 822, y, 190, 36, t("free"), d.free, size=15, on=not d.ruling and d.mode != HOLD)
        self._button(x + 1018, y, 156, 36, t("random"), d.surprise, size=15)
        logic = bool(s.world_logic.value)
        self._button(x + 1180, y, 176, 36, f"{t('world_logic')}: {t('on' if logic else 'off')}", self._set(s.world_logic, not logic), on=logic, size=15)
        for i, (tint, key) in enumerate(((EVERYONE, "seen_all"), (FILE, "seen_file"), (DLC, "seen_dlc"))):
            self._box(x + 820 + i * 190, y + 49, 5, 16, tint, 3)
            self._label(x + 832 + i * 190, y + 46, 170, t(key), 13)
        y += 46
        sky, climate = (WORLD, self.region) if self.region else (d.place[0], d.climate)
        ruling = {*s.region_looks().values(), d.look} if d.mode == HOLD else {d.ruling}
        for group in GROUPS:
            self._label(x, y, 400, t("group_" + group), 15, AMBER)
            y += 23
            looks = [look for look in LOOKS.values() if look.group == group]
            for i, look in enumerate(looks):
                shown = resolve(look.name, sky, climate, logic, d.file)
                here = shown is not None and shown.look == look.name and not (look.needs_file and not d.file)
                stripe = FILE if look.needs_file else DLC if group == "dlc" else EVERYONE
                self._button(x + i % 7 * 195, y + i // 7 * 45, 189, 40, d.name(look.name), lambda name=look.name: d.choose(name, self.region),
                             on=look.name in ruling, size=15, stripe=stripe, faint=not here)
            y += ((len(looks) - 1) // 7 + 1) * 45 + 3

    # --- stories
    def _tab_stories(self, x: float, y: float) -> None:
        d, t = self.d, self.d.t
        self._switch(x, y, 230, t("tab_stories").capitalize(), s.stories_on)
        self._label(x + 256, y + 10, 100, t("how_often"))
        for i, (key, value) in enumerate(s.QUIET.items()):
            self._button(x + 360 + i * 134, y, 128, 40, t(key), self._set(s.quiet, value), on=s.number(s.quiet) == value, size=16)
        self._button(x + 790, y, 270, 40, t("story_now"), lambda: d.tell(None), size=16)
        self._button(x + 1068, y, 288, 40, t("story_end"), d.end_story if d.teller.telling else None, size=16, faint=not d.teller.telling)
        self._stepper(x, y + 52, t("quiet"), s.quiet, (0, 1, 3, 5, 8, 12, 17, 25, 35, 50, 70, 90))
        for i, theme in enumerate(THEMES):
            option = s.themes[theme]
            self._button(x + 700 + i * 166, y + 52, 158, 38, t("theme_" + theme), self._set(option, not option.value), on=bool(option.value),
                         size=15, stripe=THEME_TINT[theme])
        y += 108
        for i, story in enumerate(BOOK.values()):
            told = d.teller.story is story
            self._button(x + i % 5 * 273, y + i // 5 * 62, 265, 54, story.title[d.german], lambda name=story.name: d.tell(name), on=told, size=16,
                         stripe=THEME_TINT[story.theme], faint=not s.themes[story.theme].value)

    # --- lottery
    def _tab_lottery(self, x: float, y: float) -> None:
        d, t = self.d, self.d.t
        self._switch(x, y, 230, t("tab_lottery").capitalize(), s.lottery_on)
        self._button(x + 240, y, 170, 40, t("draw_now"), d.draw, size=16)
        self._switch(x + 420, y, 330, t("lottery_order"), s.lottery_order)
        self._button(x + 1000, y, 170, 40, t("defaults"), self._set(s.tickets, dict(DEFAULT)), size=16)
        self._button(x + 1180, y, 176, 40, t("none_all"), self._set(s.tickets, {}), size=16)
        self._stepper(x, y + 48, t("at_least"), s.lottery_from, (1, 2, 5, 10, 15, 20, 30, 45, 60, 120))
        self._stepper(x + 690, y + 48, t("at_most"), s.lottery_to, (1, 2, 5, 10, 15, 20, 30, 45, 60, 120))
        y += 98
        tickets = s.ticket_counts()

        def change(name: str, by: int) -> Callable[[], None]:
            changed = {**tickets, name: min(MOST, max(0, tickets.get(name, 0) + by))}
            return self._set(s.tickets, {key: count for key, count in changed.items() if count})      # the order is the playlist

        for i, look in enumerate(LOOKS.values()):
            left, top, count = x + i // 15 * 341, y + i % 15 * 38.4, tickets.get(look.name, 0)
            stripe = FILE if look.needs_file else DLC if look.group == "dlc" else EVERYONE
            self._button(left, top, 206, 35, d.name(look.name), None, size=14, stripe=stripe, faint=not count)
            self._button(left + 208, top, 30, 35, "-", change(look.name, -1) if count else None, faint=not count)
            self._button(left + 240, top, 58, 35, f"{chance(tickets, look.name):.0%}", None, size=14, faint=not count)
            self._button(left + 300, top, 30, 35, "+", change(look.name, 1) if count < MOST else None, faint=count >= MOST)

    # --- time
    def _tab_time(self, x: float, y: float) -> None:
        d, t = self.d, self.d.t
        for i, (key, hour) in enumerate(MOMENTS.items()):
            self._button(x + i * 151, y, 145, 44, t(key), lambda hour=hour: d.set_hour(hour), size=16)
        y += 72
        self._label(x, y + 8, 200, t("clock"), 18, WHITE)
        for i, (text, mode) in enumerate(s.CLOCKS.items()):
            self._button(x + 200 + i * 236, y, 228, 42, t("clock_" + mode), self._set(s.clock, text), on=s.clock.value == text)
        y += 58
        self._label(x, y + 8, 200, t("skip"), 18, WHITE)
        for i, (text, skip) in enumerate(s.SKIPS.items()):
            self._button(x + 200 + i * 236, y, 228, 42, t("skip_" + skip), self._set(s.skip, text), on=s.skip.value == text)
        y += 76
        hours = [h / 2 for h in range(49)]
        clock = lambda h: f"{int(h):02d}:{int(h % 1 * 60):02d}"  # noqa: E731
        for i, (key, option, values, show) in enumerate((
                ("day_speed", s.day_speed, SPEEDS, lambda v: f"{v:g}x"), ("night_speed", s.night_speed, SPEEDS, lambda v: f"{v:g}x"),
                ("loop_from", s.loop_from, hours, clock), ("loop_to", s.loop_to, hours, clock),
                ("loop_speed", s.loop_speed, SPEEDS[1:], lambda v: f"{v:g}x"), ("scrub", s.scrub, (0.25, 0.5, 1, 1.5, 2, 3, 4, 6), lambda v: f"{v:g}"))):
            self._stepper(x, y + i * 52, t(key), option, values, show)
        self._switch(x + 760, y, 420, t("carry"), s.carry)
        for i in range(3):
            self._label(x + 760, y + 54 + i * 26, WIDTH - 2 * PAD - 760, t(f"carry_{i}"), 15)

    # --- settings
    def _tab_settings(self, x: float, y: float) -> None:
        d, t = self.d, self.d.t
        self._switch(x, y, 420, t("world_logic"), s.world_logic)
        self._switch(x + 440, y, 460, t("resume"), s.resume)
        self._stepper(x, y + 66, t("fade"), s.fade, (2, 5, 10, 20, 30, 45, 60, 90, 120))
        self._stepper(x, y + 118, t("minutes"), s.minutes, (0, 5, 10, 15, 30, 45, 60, 90, 120, 180))
        y += 190
        self._label(x, y + 8, 200, t("language"), 18, WHITE)
        for i, value in enumerate(s.LANGUAGES):
            self._button(x + 200 + i * 236, y, 228, 42, value, self._set(s.language, value), on=s.language.value == value)
        y += 58
        self._label(x, y + 8, 200, t("messages"), 18, WHITE)
        for i, (value, key) in enumerate(zip(s.MESSAGES, ("msg_own", "msg_story", "msg_none"), strict=True)):
            self._button(x + 200 + i * 236, y, 228, 42, t(key), self._set(s.messages, value), on=s.messages.value == value)
        self._label(x, y + 76, WIDTH - 2 * PAD, t("file_yes" if d.file else "file_no"), 17, EVERYONE if d.file else AMBER)
        y += 190
        self._button(x, y, 560, 44, t("remove_sure" if self._sure else "remove"), self._remove, on=self._sure, size=17)
        for i in range(2):
            self._label(x, y + 54 + i * 26, WIDTH - 2 * PAD, t(f"remove_{i}"), 15)

    def _remove(self) -> None:
        if self._asked:
            self.take_out()
        else:
            self._sure = True


assert WORLD in SKIES
