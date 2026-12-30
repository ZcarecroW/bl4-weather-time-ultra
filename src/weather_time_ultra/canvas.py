"""Drawing with the engine's own widgets (UMG): a canvas in 1920x1080 units and the short notice on the screen. No files needed.
Game thread only. Keeps nothing but WeakPointers: the viewport holds the widgets, and a new map takes them away."""
from __future__ import annotations

import time
from typing import Any

import unrealsdk
from unrealsdk.unreal import WeakPointer

COLLAPSED, HIT_TEST_INVISIBLE = 1, 3                     # ESlateVisibility
DESIGN_W, DESIGN_H = 1920.0, 1080.0


def new(path: str, outer: Any, name: str | None = None) -> Any:
    cls = unrealsdk.find_object("Class", path)
    return unrealsdk.construct_object(cls, outer, name) if name else unrealsdk.construct_object(cls, outer)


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


def library(name: str) -> Any: return unrealsdk.find_object("Class", f"/Script/UMG.{name}").ClassDefaultObject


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
        # a fresh name each time: a removed, uncollected widget of the same name would be recycled in place
        root = new("/Script/UMG.UserWidget", pc, f"{__package__}_{time.monotonic_ns() % 10**12}")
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

    def anchored(self, widget: Any, ax: float, ay: float, dx: float = 0, dy: float = 0, w: float | None = None, h: float | None = None) -> Any:
        """Holds the widget at a point of the screen (0..1), any aspect ratio. The same point of the widget lies there, so 0 and 1 stay inside."""
        self.root.WidgetTree.RootWidget.AddChild(widget)
        slot, point = widget.Slot, vec(ax, ay)
        slot.SetAnchors(unrealsdk.make_struct("Anchors", Minimum=point, Maximum=point))
        slot.SetAlignment(point)
        slot.SetPosition(vec(dx, dy))
        if w is None or h is None: slot.SetAutoSize(True)
        else: slot.SetSize(vec(w, h))
        return widget

    def show(self, on: bool) -> None:
        """For overlays without input (readout, crosshair): cheaper than building them again."""
        if (root := self.root) is not None: root.SetVisibility(HIT_TEST_INVISIBLE if on else COLLAPSED)

    def box(self, x: float, y: float, w: float, h: float, fill: Any, z: int = 0) -> Any:
        border = new("/Script/UMG.Border", self.root.WidgetTree)
        border.SetBrushColor(fill)
        border.SetVisibility(HIT_TEST_INVISIBLE)
        return self.place(border, x, y, w, h, z)

    def text(self, x: float, y: float, w: float, h: float, value: str, size: int = 22, tint: Any = None, z: int = 1) -> Any:
        block = new("/Script/UMG.TextBlock", self.root.WidgetTree)
        font = block.Font
        font.Size = max(6.0, size * 0.75 * self.scale)       # size in pixels of the design; the engine counts points, 4/3 pixels each
        block.SetFont(font)
        block.SetColorAndOpacity(unrealsdk.make_struct("SlateColor", SpecifiedColor=tint or colour(1, 1, 1)))
        block.SetText(value)
        block.SetVisibility(HIT_TEST_INVISIBLE)
        return self.place(block, x, y, w, h, z)

    def remove(self) -> None:
        if (root := self.root) is not None: root.RemoveFromParent()
        self._root = WeakPointer()


# ---- notice: never takes input
class _N: overlay: Overlay | None = None; until = 0.0


def notice(pc: Any, value: str, seconds: float = 4.0, width: float = 600.0) -> None:
    clear_notice()
    _N.overlay = o = Overlay(pc, 20)
    o.root.SetVisibility(HIT_TEST_INVISIBLE)
    o.box(960 - width / 2, 150, width, 64, colour(0.02, 0.07, 0.10, 0.85))
    o.text(984 - width / 2, 165, width - 48, 44, value, 24)
    _N.until = time.monotonic() + seconds


def notice_tick() -> None:
    if _N.overlay is not None and time.monotonic() > _N.until: clear_notice()


def clear_notice() -> None:
    if _N.overlay is not None: _N.overlay.remove()
    _N.overlay = None


# ---- input back to the game
def release_input(pc: Any, menu_below: bool = False) -> None:
    """The input mode belongs to the window, not to the controller: needed after travel too, with the new controller."""
    lib = library("WidgetBlueprintLibrary")
    if menu_below or pc.Pawn is None: lib.SetInputMode_GameAndUIEx(pc, None, 0, False, False)      # a game menu or the title is below
    else: lib.SetInputMode_GameOnly(pc, True)
    lib.SetFocusToGameViewport()
