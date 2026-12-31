"""Drawing with the engine's own widgets (UMG): a canvas in 1920x1080 units and the short notice on the screen. No files needed.
Game thread only. Keeps nothing but WeakPointers: the viewport holds the widgets, and a new map takes them away.

``Overlay`` is drawn once (the notice), ``Stage`` stays and is only told what changes (the window)."""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import unrealsdk
from unrealsdk.unreal import WeakPointer

from . import letters

VISIBLE, COLLAPSED, HIT_TEST_INVISIBLE, ONLY_CHILDREN = 0, 1, 3, 4      # ESlateVisibility
DESIGN_W, DESIGN_H = 1920.0, 1080.0
_classes: dict[str, Any] = {}                            # classes of the engine itself: they stay as long as the game runs


def class_of(path: str) -> Any:
    if (cls := _classes.get(path)) is None:
        cls = _classes[path] = unrealsdk.find_object("Class", path)
    return cls


def new(path: str, outer: Any, name: str | None = None) -> Any:
    return unrealsdk.construct_object(class_of(path), outer, name) if name else unrealsdk.construct_object(class_of(path), outer)


def control(kind: str, outer: Any) -> Any:
    """An invisible Button, CheckBox or Slider above drawn parts. It never gets the keyboard: a widget that has it keeps the arrow keys
    and the D-pad for itself, and the mod would not see them any more."""
    widget = new(f"/Script/UMG.{kind}", outer)
    widget.IsFocusable = False                           # only counts before the widget is placed
    widget.SetRenderOpacity(0.0)
    return widget


def vec(x: float, y: float) -> Any: return unrealsdk.make_struct("Vector2D", X=float(x), Y=float(y))


def colour(r: float, g: float, b: float, a: float = 1.0) -> Any:
    """Screen colours 0..1; UMG wants linear values."""
    lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4  # noqa: E731
    return unrealsdk.make_struct("LinearColor", R=lin(r), G=lin(g), B=lin(b), A=float(a))


FONT = "/Game/Fonts/Industry"                            # the game's own: it has the letters of every language the game speaks
MEDIUM, BOLD = "Medium", "Bold"


def typeface() -> Any | None:
    """None: the engine's font, which has no Thai and is nobody's first choice. The game may have thrown the font out of its memory
    meanwhile, so it is looked for with each text; the texts themselves keep it."""
    try:
        return unrealsdk.find_object("Font", f"{FONT}.Industry")
    except ValueError:
        pass
    if FONT in _tried:
        return None
    _tried.add(FONT)
    try:
        unrealsdk.load_package(FONT)
        return unrealsdk.find_object("Font", f"{FONT}.Industry")
    except Exception:  # noqa: BLE001 - whatever the game answers: the window comes with the engine's font then
        return None


_tried: set[str] = set()


def library(name: str) -> Any: return class_of(f"/Script/UMG.{name}").ClassDefaultObject


class Overlay:
    """One UserWidget with a canvas. Positions and sizes in 1920x1080 units."""

    def __init__(self, pc: Any, z: int) -> None:
        layout = library("WidgetLayoutLibrary")
        size, dpi = layout.GetViewportSize(pc), float(layout.GetViewportScale(pc)) or 1.0
        width, height = (size.X / dpi, size.Y / dpi) if size.X > 100 else (DESIGN_W, DESIGN_H)
        # one scale for both directions, in the middle: nothing is stretched on wide or tall screens
        self.scale = min(width / DESIGN_W, height / DESIGN_H)
        self.left, self.top = (width - DESIGN_W * self.scale) / 2, (height - DESIGN_H * self.scale) / 2
        self.width, self.height = width, height
        # A fresh name each time: a removed, uncollected widget of the same name would be recycled in place. As long as the number
        # fits into 32 bits the game keeps it apart from the name; else every new name would stay in its table for good.
        root = new("/Script/UMG.UserWidget", pc, f"{__package__}_{1 + time.monotonic_ns() // 1000 % 2_000_000_000}")
        root.WidgetTree = new("/Script/UMG.WidgetTree", root)
        root.WidgetTree.RootWidget = new("/Script/UMG.CanvasPanel", root.WidgetTree)
        self._root = WeakPointer(root)
        root.AddToViewport(z)

    @property
    def root(self) -> Any | None: return self._root()

    def place(self, widget: Any, x: float, y: float, w: float, h: float, z: int = 0) -> Any:
        self.root.WidgetTree.RootWidget.AddChild(widget)
        slot = widget.Slot
        slot.SetPosition(self.point(x, y))
        slot.SetSize(vec(w * self.scale, h * self.scale))
        slot.SetZOrder(z)
        return widget

    def point(self, x: float, y: float) -> Any: return vec(self.left + x * self.scale, self.top + y * self.scale)

    def fill(self, widget: Any, z: int = 0) -> Any:
        """Over the whole screen, whatever its shape."""
        self.root.WidgetTree.RootWidget.AddChild(widget)
        widget.Slot.SetPosition(vec(0, 0))
        widget.Slot.SetSize(vec(self.width, self.height))
        widget.Slot.SetZOrder(z)
        return widget

    def box(self, x: float, y: float, w: float, h: float, fill: Any, z: int = 0) -> Any:
        border = new("/Script/UMG.Border", self.root.WidgetTree)
        border.SetBrushColor(fill)
        border.SetVisibility(HIT_TEST_INVISIBLE)
        return self.place(border, x, y, w, h, z)

    def text(self, x: float, y: float, w: float, h: float, value: str, size: int = 22, tint: Any = None, z: int = 1) -> Any:
        block = new("/Script/UMG.TextBlock", self.root.WidgetTree)
        self.set_font(block, size)
        block.SetColorAndOpacity(unrealsdk.make_struct("SlateColor", SpecifiedColor=tint or colour(1, 1, 1)))
        block.SetText(value)
        block.SetVisibility(HIT_TEST_INVISIBLE)
        return self.place(block, x, y, w, h, z)

    def set_font(self, block: Any, size: int, face: str = MEDIUM) -> None:
        font = block.Font
        if (own := typeface()) is not None:
            font.FontObject, font.TypefaceFontName = own, face
        font.Size = max(6.0, size * 0.75 * self.scale)       # size in pixels of the design; the engine counts points, 4/3 pixels each
        block.SetFont(font)

    def remove(self) -> None:
        if (root := self.root) is not None: root.RemoveFromParent()
        self._root = WeakPointer()


# ---- a window that stays
CONTROLS = ("CheckBox", "Button", "Slider")              # invisible, they only take the mouse
Rgb = tuple[float, ...]


class _Seat:
    """One widget of the window, and what the game was told about it last."""

    def __init__(self) -> None:
        self.widget, self.slot = WeakPointer(), WeakPointer()
        self.place: tuple[float, ...] = ()               # empty: not built yet
        self.tint: Rgb = ()
        self.text: str | None = None
        self.size, self.face, self.shown = 0, "", True
        self.means = ""                                  # what a click on it does, in words


@dataclass(eq=False)
class Part:
    """What one widget shall look like. Called, it gives the widget that shows it: None before it is built and after a new map."""
    kind: str                                            # Border, TextBlock or one of CONTROLS
    layer: int                                           # what lies above what
    x: float
    y: float
    w: float
    h: float
    tint: Rgb = ()
    text: str = ""
    size: int = 0                                        # of the letters; of a slider: its end
    face: str = MEDIUM
    seat: _Seat = field(default_factory=_Seat)

    def __call__(self) -> Any | None: return self.seat.widget()

    @property
    def place(self) -> tuple[float, ...]: return self.x, self.y, self.w, self.h

    @property
    def stands(self) -> bool:
        """Whether the widget looks like this already."""
        seat = self.seat
        return seat.shown and seat.place == self.place and seat.tint == self.tint and (
            self.kind != "TextBlock" or (seat.text == self.text and seat.size == self.size and seat.face == self.face))


class Sheet:
    """A canvas whose content is described anew after every change, while its widgets stay. A new widget costs the game about a tenth
    of a millisecond, and as much again when it is thrown away; telling an old one what changed costs a hundredth. So the first part
    of a kind and layer gets the first widget of that kind and layer again, and only differences are told."""

    def __init__(self, stage: Stage, z: int) -> None:
        self.stage = stage
        canvas = new("/Script/UMG.CanvasPanel", stage.root.WidgetTree)
        canvas.SetVisibility(COLLAPSED)
        self.canvas, self.shown = WeakPointer(stage.fill(canvas, z)), False
        self._seats: dict[tuple[str, int], list[_Seat]] = {}
        self._to_do: deque[tuple[_Seat, Part | None]] = deque()

    def describe(self, parts: list[Part]) -> None:
        self._to_do.clear()
        used: dict[tuple[str, int], int] = {}
        for part in parts:
            key = part.kind, part.layer
            seats, place = self._seats.setdefault(key, []), used.get(key, 0)
            used[key] = place + 1
            if place == len(seats):
                seats.append(_Seat())
            part.seat = seats[place]
            if not part.stands:
                self._to_do.append((part.seat, part))
        for key, seats in self._seats.items():
            self._to_do.extend((seat, None) for seat in seats[used.get(key, 0):] if seat.shown and seat.place)

    def work(self, until: float) -> bool:
        """Goes on until the time is used up, at least one step. True when everything is done."""
        while self._to_do:
            seat, part = self._to_do.popleft()
            if part is None:
                seat.shown = False
                if (widget := seat.widget()) is not None:
                    widget.SetVisibility(COLLAPSED)
            else:
                self._carry_out(seat, part)
            if time.perf_counter() >= until:
                break
        return not self._to_do

    def _carry_out(self, seat: _Seat, part: Part) -> None:
        if (widget := seat.widget()) is None:
            self._build(seat, part)
        elif not seat.shown:
            widget.SetVisibility(VISIBLE if part.kind in CONTROLS else HIT_TEST_INVISIBLE)
        seat.shown = True
        if seat.place != part.place:
            slot, scale = seat.slot(), self.stage.scale
            slot.SetPosition(self.stage.point(part.x, part.y))
            if seat.place[2:] != part.place[2:]:
                slot.SetSize(vec(part.w * scale, part.h * scale))
            seat.place = part.place
        self.stage.dress(part, part.tint, part.text)

    def _build(self, seat: _Seat, part: Part) -> None:
        tree = self.stage.root.WidgetTree
        if part.kind in CONTROLS:
            widget = control(part.kind, tree)
            if part.kind == "CheckBox":
                widget.WidgetStyle.CheckBoxType = 1      # drawn as a button: the whole area takes the click
            elif part.kind == "Slider":
                widget.SetMaxValue(float(part.size))
                widget.SetStepSize(0.0)
                widget.SetIndentHandle(False)
        else:
            widget = new(f"/Script/UMG.{part.kind}", tree)
            widget.SetVisibility(HIT_TEST_INVISIBLE)
        self.canvas().AddChild(widget)
        slot = widget.Slot
        slot.SetZOrder(part.layer)
        seat.widget, seat.slot, seat.place = WeakPointer(widget), WeakPointer(slot), ()

    def turn(self, on: bool) -> None:
        if on != self.shown and (canvas := self.canvas()) is not None:
            canvas.SetVisibility(ONLY_CHILDREN if on else COLLAPSED)
            self.shown = on


class Stage(Overlay):
    """A window with tabs: one sheet for its frame, one for each tab, one on top of everything for a question. Building is spread over
    several frames; a tab is shown when it is complete, and kept for the next visit."""
    PER_FRAME = 0.004                                    # seconds of one frame that building may take
    FRAME, TOP = "frame", "top"

    def __init__(self, pc: Any, z: int) -> None:
        super().__init__(pc, z)
        self.fill(control("Button", self.root.WidgetTree))      # takes the clicks beside the window
        self.sheets: dict[str, Sheet] = {}
        self._waiting: list[str] = []
        self.begun = 0.0                                 # when the window began to describe itself: that counts as well

    def present(self, frame: list[Part], tab: str, parts: list[Part], top: list[Part]) -> None:
        """``top``: a question. Empty: there is none."""
        contents = [(self.FRAME, frame, 1), (tab, parts, 2)]
        if top or self.TOP in self.sheets:
            contents.append((self.TOP, top, 9))
        for name, content, z in contents:
            if name not in self.sheets:
                self.sheets[name] = Sheet(self, z)
            self.sheets[name].describe(content)
        self._waiting = [name for name, *_rest in contents]
        self._asks = bool(top)
        self._work()

    _asks = False

    @property
    def busy(self) -> bool: return bool(self._waiting)

    def work(self) -> None:
        self.begun = time.perf_counter()
        self._work()

    def _work(self) -> None:
        until = max(self.begun + self.PER_FRAME, time.perf_counter() + 0.001)
        while self._waiting and self.sheets[self._waiting[0]].work(until):
            if (name := self._waiting.pop(0)) == self.TOP:
                self.sheets[name].turn(self._asks)
            elif name != self.FRAME:
                for other, sheet in self.sheets.items():
                    if other != self.TOP:
                        sheet.turn(other in (self.FRAME, name))

    def dress(self, part: Part, tint: Rgb = (), text: str | None = None) -> None:
        """Colour and words of one part, at once. The game hears nothing when nothing changes."""
        seat, widget = part.seat, part()
        if widget is None:
            return
        if part.kind == "TextBlock" and (seat.size, seat.face) != (part.size, part.face):
            self.set_font(widget, part.size, part.face)
            seat.size, seat.face = part.size, part.face
        if part.kind == "TextBlock" and text is not None and seat.text != text:
            widget.SetText(text)
            seat.text = text
        if tint and seat.tint != tint:
            if part.kind == "TextBlock":
                widget.SetColorAndOpacity(unrealsdk.make_struct("SlateColor", SpecifiedColor=colour(*tint)))
            else:
                widget.SetBrushColor(colour(*tint))
            seat.tint = tint

    def move(self, part: Part, x: float) -> None:
        """One part sideways, at once."""
        seat = part.seat
        if seat.place and abs(seat.place[0] - x) > 0.05 and (slot := seat.slot()) is not None:
            slot.SetPosition(self.point(x, part.y))
            seat.place = (x, *seat.place[1:])


# ---- notice: never takes input
class _N: overlay: Overlay | None = None; until = 0.0


def notice(pc: Any, value: str, seconds: float = 4.0) -> None:
    """As wide as its longest line, up to 900. The first line is the message, further ones say what else has happened."""
    clear_notice()
    _N.overlay = o = Overlay(pc, 20)
    o.root.SetVisibility(HIT_TEST_INVISIBLE)
    first, _, rest = value.partition("\n")
    texts = [(letters.wrap(first, 852, 24), 24, colour(1, 1, 1)), (letters.wrap(rest, 852, 18), 18, colour(0.8, 0.84, 0.88))][:2 if rest else 1]
    width = 48 + max(260.0, *(letters.width(line) * size for text, size, _tint in texts for line in text.split("\n")))
    o.box(960 - width / 2, 150, width, 30 + sum(letters.height(text, size) for text, size, _tint in texts), colour(0.02, 0.07, 0.10, 0.85))
    y = 163.0
    for text, size, tint in texts:
        o.text(984 - width / 2, y, width - 48, letters.height(text, size), letters.plain(text), size, tint)
        y += letters.height(text, size)
    _N.until = time.monotonic() + seconds + 0.04 * len(rest)


def notice_tick() -> None:
    if _N.overlay is not None and time.monotonic() > _N.until: clear_notice()


def clear_notice() -> None:
    if _N.overlay is not None: _N.overlay.remove()
    _N.overlay = None


# ---- input back to the game
def release_input(pc: Any, menu_below: bool = False) -> bool:
    """The input mode belongs to the window, not to the controller: needed after travel too, with the new controller. False: there is no body, so
    the game has got it back only by half."""
    lib, whole = library("WidgetBlueprintLibrary"), not menu_below and pc.Pawn is not None
    if whole: lib.SetInputMode_GameOnly(pc, True)
    else: lib.SetInputMode_GameAndUIEx(pc, None, 0, False, False)            # a game menu or the title is below
    lib.SetFocusToGameViewport()
    return whole
