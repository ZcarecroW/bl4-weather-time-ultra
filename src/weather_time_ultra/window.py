"""The mod's window: a control centre with tabs, a time bar that is always there, and a line that says what is going on.

Drawn with UMG widgets, no pak needed. Buttons are polled, not bound: an invisible button lies over a drawn box. After each click the
window is drawn anew from the settings, so it can never show something else than what is set. The game goes on meanwhile; its keys are
blocked as long as the window is open, and it closes by itself after five minutes without the mouse on a button.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import unrealsdk
from unrealsdk.unreal import BoundFunction, WeakPointer

from . import settings as s
from .canvas import Overlay, clear_notice, colour, library, new, release_input, vec
from .catalog import GROUPS, LOOKS, OPEN_CLIMATES, SKIES, WORLD, resolve
from .daytime import MOMENTS, clock_text, fraction_of, hour_of, is_night
from .director import HOLD, Director
from .lottery import DEFAULT, MOST, chance
from .stories import THEMES
from .story_book import BOOK

X, Y, WIDTH, HEIGHT = 260.0, 84.0, 1400.0, 912.0
PAD = 22.0
TABS = ("weather", "stories", "lottery", "time", "settings")
IDLE_SECONDS = 300.0
KEYS = ("W A S D E F G Q R T V X Z C I J K M Tab Escape SpaceBar LeftShift LeftControl One Two Three Four End LeftMouseButton "
        "RightMouseButton MiddleMouseButton MouseScrollUp MouseScrollDown").split()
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
    widget: WeakPointer
    box: WeakPointer
    fill: Rgb
    hot: Rgb
    action: Callable[[], None] | None = None
    hold: int = 0                                 # -1, 1: works as long as it is pressed
    label: str = ""


class Window:
    def __init__(self, director: Director) -> None:
        self.d = director
        self.tab = "weather"
        self.region = ""                          # climate the weather tiles apply to, empty = everywhere
        self.overlay: Overlay | None = None
        self.buttons: list[_Button] = []
        self.pc = WeakPointer()
        self.had_cursor = False
        self._pressed: _Button | None = None
        self._hot: _Button | None = None
        self._used_at = self._drawn_at = 0.0
        self._live: dict[str, WeakPointer] = {}
        self._keys = WeakPointer()
        self._number = 0
        self._said, self._said_until = "", 0.0

    @property
    def is_open(self) -> bool:
        return self.overlay is not None

    # --- open and close ---------------------------------------------------------------------------------------------------------------
    def toggle(self, pc: Any, now: float) -> None:
        self.close() if self.is_open else self.open(pc, now)

    def open(self, pc: Any, now: float) -> None:
        if self.is_open or pc is None or pc.Pawn is None:
            return
        self.pc, self.had_cursor = WeakPointer(pc), bool(pc.bShowMouseCursor)
        self._used_at = now
        clear_notice()
        self._draw(pc)
        assert self.overlay is not None
        pc.bShowMouseCursor = True
        pc.SetIgnoreLookInput(True)               # counters: exactly one False each on closing
        pc.SetIgnoreMoveInput(True)
        library("WidgetBlueprintLibrary").SetInputMode_GameAndUIEx(pc, self.overlay.root, 0, False, False)
        self._block(pc, KEYS)

    def close(self) -> None:
        if self.overlay is None:
            return
        self.overlay.remove()
        self._forget()
        if (pc := self.pc()) is None:
            return
        self._block(pc, ())
        pc.SetIgnoreLookInput(False)
        pc.SetIgnoreMoveInput(False)
        if not self.had_cursor:
            pc.bShowMouseCursor = False
        release_input(pc, self.had_cursor)

    def _forget(self) -> None:
        self.overlay, self.buttons, self._pressed, self._hot, self._live = None, [], None, None, {}
        self.d.clock.scrub = 0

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
    def tick(self, pc: Any, now: float, close_key: bool) -> None:
        if self.overlay is None:
            return
        if (owner := self.pc()) is None or owner._get_address() != pc._get_address() or self.overlay.root is None:
            self._forget()                        # new map: the widgets went with the old controller
            self._keys = WeakPointer()
            release_input(pc, bool(pc.bShowMouseCursor))
            return
        if close_key or now - self._used_at > IDLE_SECONDS:
            self.close()
            return
        hot = next((b for b in self.buttons if (w := b.widget()) is not None and w.IsHovered()), None)
        if hot is not self._hot:
            for button in (self._hot, hot):
                if button is not None and (box := button.box()) is not None:
                    box.SetBrushColor(colour(*(button.hot if button is hot else button.fill)))
            self._hot = hot
        if hot is not None:
            self._used_at = now
        held = self._pressed
        if held is None:
            if hot is not None and hot.widget().IsPressed():
                self._pressed = hot
                self.d.clock.scrub = hot.hold
        elif (widget := held.widget()) is None or not widget.IsPressed():
            self._pressed = None
            self.d.clock.scrub = 0
            if held is hot and held.action is not None:
                held.action()
                if self.is_open:
                    self._draw(pc)
                return
        if now - self._drawn_at > 0.2:
            self._drawn_at = now
            self._refresh()

    def _refresh(self) -> None:
        """What changes by itself: clock, marker, status line."""
        fraction = self.d.world.time if self.d.ready else None
        for name, value in (("clock", clock_text(fraction) if fraction is not None else "--:--"), ("status", self._said if self._drawn_at < self._said_until else self.d.status())):
            if (text := self._live[name]()) is not None:
                text.SetText(value)
        if fraction is not None and (marker := self._live["marker"]()) is not None and self.overlay is not None:
            place = X + 190 + hour_of(fraction) / 24.0 * 760 - 3
            marker.Slot.SetPosition(vec(place * self.overlay.sx, (Y + 18) * self.overlay.sy))

    # --- building blocks --------------------------------------------------------------------------------------------------------------
    def _button(self, x: float, y: float, w: float, h: float, label: str, action: Callable[[], None] | None, *, on: bool = False,
                size: int = 17, stripe: Rgb | None = None, faint: bool = False, hold: int = 0, fill: Rgb | None = None) -> None:
        o = self.overlay
        assert o is not None
        fill = AMBER if on else fill or FIELD
        box = o.box(x, y, w, h, colour(*fill), 2)
        if stripe is not None:
            o.box(x, y, 5, h, colour(*stripe), 3)
        if label:
            left = 14 if stripe is not None else 10
            o.text(x + left, y + (h - size * 1.45) / 2, w - left - 4, size * 1.5, label, size, colour(*(INK if on else DIM if faint else WHITE)), 4)
        if action is None and not hold:
            return
        button = new("/Script/UMG.Button", o.root.WidgetTree)
        button.SetRenderOpacity(0.0)
        o.place(button, x, y, w, h, 5)
        self.buttons.append(_Button(WeakPointer(button), WeakPointer(box), fill, AMBER_HOT if on else FIELD_HOT, action, hold, label))

    def _label(self, x: float, y: float, w: float, value: str, size: int = 16, tint: Rgb = GREY) -> Any:
        assert self.overlay is not None
        return self.overlay.text(x, y, w, size * 1.5, value, size, colour(*tint), 4)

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
        if self.overlay is not None:
            self.overlay.remove()
        self.overlay = o = Overlay(pc, 1000)
        self.buttons, self._pressed, self._hot = [], None, None
        shield = new("/Script/UMG.Button", o.root.WidgetTree)       # takes the clicks beside the window
        shield.SetRenderOpacity(0.0)
        o.place(shield, 0, 0, 1920, 1080, 0)
        o.box(X, Y, WIDTH, HEIGHT, colour(*PANEL, 0.95), 1)
        self._time_bar()
        t = self.d.t
        for i, tab in enumerate(TABS):
            self._button(X + PAD + i * 230, Y + 110, 222, 42, t("tab_" + tab), lambda tab=tab: setattr(self, "tab", tab), on=tab == self.tab, size=18)
        self._button(X + WIDTH - PAD - 180, Y + 110, 180, 42, t("close"), self.close, size=18)
        getattr(self, "_tab_" + self.tab)(X + PAD, Y + 168)
        status = self._label(X + PAD, Y + HEIGHT - 38, WIDTH - 2 * PAD, "", 18, AMBER)
        self._live["status"] = WeakPointer(status)
        self._refresh()

    def _time_bar(self) -> None:
        o, t = self.overlay, self.d.t
        assert o is not None
        self._live["clock"] = WeakPointer(o.text(X + PAD, Y + 14, 150, 56, "", 38, colour(*AMBER), 4))
        for half in range(48):
            night = is_night(fraction_of(half / 2 + 0.25))
            light = 0.0 if night else math.sin(math.pi * (half / 2 + 0.25 - 5.4) / 14.9)
            tint = (0.07, 0.09, 0.20) if night else (0.28 + 0.42 * light, 0.26 + 0.42 * light, 0.34 + 0.38 * light)
            self._button(X + 190 + half * 760 / 48, Y + 24, 760 / 48 - 1, 34, "", lambda h=half / 2: self.d.set_hour(h), fill=tint)
        for hour in range(0, 25, 6):
            self._label(X + 182 + hour / 24 * 760, Y + 60, 40, f"{hour}", 13)
        marker = o.box(X + 190, Y + 18, 6, 46, colour(*AMBER), 6)
        self._live["marker"] = WeakPointer(marker)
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
            assert self.overlay is not None
            self.overlay.box(x + 820 + i * 190, y + 49, 5, 16, colour(*tint), 3)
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
        self._button(x + 1000, y, 170, 40, t("defaults"), self._set(s.tickets, dict(DEFAULT)), size=16)
        self._button(x + 1180, y, 176, 40, t("none_all"), self._set(s.tickets, {}), size=16)
        self._stepper(x, y + 48, t("at_least"), s.lottery_from, (1, 2, 5, 10, 15, 20, 30, 45, 60, 120))
        self._stepper(x + 690, y + 48, t("at_most"), s.lottery_to, (1, 2, 5, 10, 15, 20, 30, 45, 60, 120))
        y += 98
        tickets = s.ticket_counts()

        def change(name: str, by: int) -> Callable[[], None]:
            return self._set(s.tickets, {**tickets, name: min(MOST, max(0, tickets.get(name, 0) + by))})

        for i, look in enumerate(LOOKS.values()):
            left, top, count = x + i // 14 * 341, y + i % 14 * 41, tickets.get(look.name, 0)
            stripe = FILE if look.needs_file else DLC if look.group == "dlc" else EVERYONE
            self._button(left, top, 206, 37, d.name(look.name), None, size=14, stripe=stripe, faint=not count)
            self._button(left + 208, top, 30, 37, "-", change(look.name, -1) if count else None, faint=not count)
            self._button(left + 240, top, 58, 37, f"{chance(tickets, look.name):.0%}", None, size=14, faint=not count)
            self._button(left + 300, top, 30, 37, "+", change(look.name, 1) if count < MOST else None, faint=count >= MOST)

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


assert WORLD in SKIES
