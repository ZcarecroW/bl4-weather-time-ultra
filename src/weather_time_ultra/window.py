"""The mod's window: how it is opened, closed and used, and the bricks it is made of. What stands on its pages: pages.py.

Drawn with UMG widgets, no pak needed. Over each drawn box lies an invisible check box: a click stays ticked until the next look, so
none is lost while the game stutters. (Buttons only know "pressed now", and IsHovered is not reliable in this game: it only colours and
explains.) After each click the window is described anew from the settings, so it can never show something else than what is set; the
widgets stay, and the game is only told what changed (canvas.Stage).

Asking a widget costs about a hundredth of a millisecond, and there are up to 140 buttons. So each frame asks only its share of them whether the
mouse is there, all of them once in LOOK_OVER seconds, and the one that is lit at once. Only the button below the mouse can be clicked: so that one is
asked for its tick right then, the others get this question four times more seldom. And as long as the mouse stays on one button, and one reads
what it does, the others are not asked for the mouse at all. Should one of them be pressed all the same, the game's word about the mouse is not
believed any more. (Its place would be easier, but asking for that asks Windows, and that can take a tenth of a second while the desktop is being
streamed.)

Works with the mouse, the arrow keys and a controller. The game goes on meanwhile; its keys are blocked as long as the window is open.
It closes one look after its key was let go, or the game would still see that key and open the pause menu.

Whatever could push something else aside goes through ``ask``: if it does, the window shows what, and the player decides (rules.py).
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import unrealsdk
from unrealsdk.unreal import BoundFunction, WeakPointer

from . import letters
from . import settings as s
from .canvas import BOLD, MEDIUM, Part, Stage, clear_notice, library, release_input
from .daytime import clock_text, hour_of
from .director import Director
from .helpers import attempt
from .pages import AMBER, AMBER_HOT, BAR_W, BAR_X, COLUMN, FIELD, FIELD_HOT, GREY, HELP_ROOM, INK, PANEL, TABS, WHITE, About, Pages, Rgb
from .rules import Question
from .tints import bands
from .updates import Updates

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
LET_GO = 0.3                                      # seconds without a move of the slider: the sun was let go
READ_IT = 0.6                                     # seconds after a question has come in which its buttons do nothing: the second click of a double click was not meant for them
LOOK_OVER = 0.12                                  # seconds until every button has been asked once
RESTS_AFTER, CALMLY = 0.3, 4                      # seconds that the mouse has stayed on one button; and so many times less is asked then
KEYS_EVERY = 0.03                                 # seconds between two looks at the keys


@dataclass(eq=False)
class _Button:
    widget: Part                                  # called, it gives the widget; None while it is still being built
    box: Part
    fill: Rgb
    hot: Rgb
    action: Callable[[], None] | None = None
    hold: int = 0                                 # -1, 1: works as long as it is pressed
    label: str = ""
    centre: tuple[float, float] = (0.0, 0.0)
    about: About | None = None                    # what the column on the right says while the mouse is here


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


class Window(Pages):
    def __init__(self, director: Director, take_out: Callable[[], None], version: Callable[[], str]) -> None:
        self.d = director
        self.updates = Updates(version)
        self.take_out = take_out                  # removes the whole mod
        self._sure, self._sure_at = False, 0.0    # the button for it was pressed once, and when
        self.tab = TABS[0]
        self.region = ""                          # climate the weather tiles apply to, empty = everywhere
        self.group, self.theme, self.tickets_of = "vanilla", "nature", "mixes"                     # what the pages show
        self.question: Question | None = None
        self.overlay: Stage | None = None
        self.buttons: list[_Button] = []
        self.pc = WeakPointer()
        self.had_cursor = False
        self._pressed: _Button | None = None
        self._key_holds = 0                       # -1, 1: rewind or forward, held with Enter or A
        self._place: tuple[Any, ...] = ()         # which page, and what of it, was shown last
        self._sweep: list[_Button] = []           # their ticks were meant for what stood there before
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
        self._asked_up_to, self._round, self._last, self._keys_at = 0, 0, 0.0, 0.0
        self._moved_at = 0.0                      # when the mouse was last seen elsewhere than on the lit button
        self._believes = True                     # the game, when it says that the mouse is there
        self._keys = WeakPointer()
        self._number = 0
        self._said, self._said_until = "", 0.0
        self._asked = False
        self._question_at = 0.0                   # when the question has come
        self.waits_for_a_body = False             # the window was closed while there was none: the game has not got its input back as it should be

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
        attempt("language", self.d.speak)
        self.pc, self.had_cursor, self.question = WeakPointer(pc), bool(pc.bShowMouseCursor), None
        self._used_at, self._last, self._sure, self._believes = now, now, False, True
        self._chosen, self._down = None, set(ARROWS) | set(PRESS) | set(TAB_KEYS)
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
        attempt("free the mouse", self._release, pc, self.had_cursor)

    def _release(self, pc: Any, menu_below: bool) -> None:
        self.waits_for_a_body = not release_input(pc, menu_below) and not menu_below

    def body_is_back(self, pc: Any) -> None:
        """The host has closed the window while he was dead or in a scene. A menu that is open now has its own way of giving the input back."""
        if pc.Pawn is not None:
            self.waits_for_a_body = False
            if not (self.is_open or pc.bShowMouseCursor):
                self._release(pc, False)

    def _forget(self) -> None:
        self.overlay, self.buttons, self._pressed, self._hot, self._live, self.question = None, [], None, None, {}, None
        self._dragged_at, self._key_holds, self._place, self._sweep = None, 0, (), []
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
        self._said, self._said_until = letters.plain(text.replace("\n", "  ")), self._last + 5.0

    def _ask_for_updates(self) -> None:
        self.updates.ask(self._last)

    # --- asking first -----------------------------------------------------------------------------------------------------------------
    def ask(self, question: Question | None) -> None:
        """Does it at once when nothing else has to give way, and when the player does not want to be asked."""
        if question is None or not question.changes or not s.ask_first.value:
            self.d.wish(question)
        else:
            self.question, self._question_at = question, self._last
            if self._chosen is not None:          # arrow keys and controller begin at "yes"
                self._chosen = (0.0, 0.0)

    def answer(self, how: str) -> None:
        """One of the buttons. Nobody has read the question in the first moment."""
        if self._last - self._question_at >= READ_IT:
            self.decide(how)

    def decide(self, how: str) -> None:
        question, self.question = self.question, None
        if question is None:
            return
        self.d.drag(None)                         # after a rewind the clock has waited for the answer
        if how == "other" and question.other is not None:
            question.other[1]()
        elif how in ("yes", "always"):
            question.answer()
        if how == "always":
            s.put(s.ask_first, False)

    # --- every frame while open -------------------------------------------------------------------------------------------------------
    def tick(self, pc: Any, now: float, held: Callable[[str], bool]) -> None:
        """``held(key)``: whether the key is down now."""
        if self.overlay is None:
            return
        if (owner := self.pc()) is not None and owner._get_address() == pc._get_address() and self.overlay.root is None:
            self.close()                          # only the widgets are gone: the player still needs his input back
            return
        if owner is None or owner._get_address() != pc._get_address():
            self._forget()                        # new map: the widgets went with the old controller
            self._keys = WeakPointer()
            self._release(pc, bool(pc.bShowMouseCursor))
            return
        passed, self._last = min(max(now - self._last, 0.0), LOOK_OVER), now
        if look := now >= self._keys_at:
            self._keys_at = now + KEYS_EVERY
            if any([let_go(held(key)) for key, let_go in self._closers.items()]):
                if self.question is None:
                    self.close()
                    return
                self._do(pc, lambda: self.decide("no"), now)                  # Escape takes the question back first
            if now - self._used_at > IDLE_SECONDS:
                self.close()
                return
        if self.overlay.busy:                     # clicks wait: a ticked box stays ticked
            try:
                self.overlay.work()
            except Exception:
                self.close()
                raise
            return
        for button in self._sweep:                # a click on a page that was about to go: it must not press what stands there now
            if (widget := button.widget()) is not None and widget.IsChecked():
                widget.SetIsChecked(False)
        self._sweep = []
        if look and self._listen(pc, now, held) or self._mouse(pc, now, passed):
            return
        if look or now - self._drawn_at > 0.2:    # always before _refresh puts the slider to the time of the clock
            self._sun(pc, now)
        if now - self._drawn_at > 0.2:
            self._drawn_at = now
            self.updates.look(now)
            if not pc.bShowMouseCursor:           # lost, for example by switching to another program
                self._take_mouse(pc)
            self._draw(pc) if self._state() != self._drawn_state else self._refresh()

    def _do(self, pc: Any, action: Callable[[], None], now: float) -> None:
        self._used_at = now
        asked, self._sure = self._sure, False     # any other click takes the question back
        self._asked = asked
        attempt("a click", action)
        self.d.at_once()
        if self.is_open:
            self._draw(pc)

    def _share(self, passed: float) -> list[tuple[_Button, bool]]:
        """The buttons whose turn it is, first the one that is lit. And whether each is asked for a tick wherever the mouse is: that is so in every fourth round."""
        whole = max(len(self.buttons), 1)
        first, end = self._asked_up_to, self._asked_up_to + min(len(self.buttons), math.ceil(len(self.buttons) * passed / LOOK_OVER))
        share = [(self.buttons[i % whole], (i % whole + self._round + i // whole) % CALMLY == 0) for i in range(first, end)]
        self._round, self._asked_up_to = (self._round + end // whole) % CALMLY, end % whole
        return share if self._hot is None else [(self._hot, True), *share]

    def _mouse(self, pc: Any, now: float, passed: float) -> bool:
        """True after a click: the buttons are new then."""
        lit = self._hot if self._chosen is None else None                    # one that the arrow keys have chosen says nothing about the mouse
        below = lit if lit is not None and (widget := lit.widget()) is not None and widget.IsHovered() else None
        if below is None or not self._believes:
            self._moved_at = now
        rests = now - self._moved_at > RESTS_AFTER
        share, all_ticks = self._share(passed / CALMLY if rests else passed), rests or not self._believes or self._chosen is not None
        for button, in_turn in share:
            seeks, tick = below is None and self._chosen is None and button is not lit, button.action is not None and (in_turn or all_ticks)
            if not (seeks or tick) or (widget := button.widget()) is None:
                continue
            if seeks and widget.IsHovered():
                below = button
            if (tick or button is below and button.action is not None) and widget.IsChecked():
                self._believes = self._believes and (button is below or button is lit or self._chosen is not None)
                widget.SetIsChecked(False)
                self._chosen = None
                self._do(pc, button.action, now)
                return True
        holds = [button for button, _in_turn in share if button.hold] + ([self._pressed] if self._pressed is not None else [])
        pressed = next((button for button in holds if (widget := button.widget()) is not None and widget.IsPressed()), None)
        if pressed is not self._pressed:
            self._pressed, self._used_at = pressed, now
            if self._wind(pc, pressed.hold if pressed is not None else 0, now):
                return True
        if self._chosen is None:                  # a button that lost the mouse goes dark; the next one is lit when its turn comes
            self._light(below, now)
        return False

    def _wind(self, pc: Any, way: int, now: float) -> bool:
        """Rewind, forward, or let go. Then a clock that would not stay here waits until the player has decided. True: he is being asked."""
        self.d.clock.scrub = way
        if way or (question := self.d.rules.let_go_of_time()) is None:
            return False
        if s.ask_first.value:
            self.d.drag(self.d.hour)
        self._do(pc, lambda: self.ask(question), now)
        return True

    def _light(self, hot: _Button | None, now: float) -> None:
        if hot is self._hot or self.overlay is None:
            return
        for button in (self._hot, hot):
            if button is not None:
                self.overlay.dress(button.box, button.hot if button is hot else button.fill)
        self._hot, self._used_at = hot, now
        self._explain(hot.about if hot is not None else None)

    def _explain(self, about: About | None) -> None:
        """The column on the right: what the button below the mouse does, or what this page is for."""
        if self.overlay is None or self.question is not None:
            return
        title, body = attempt("explain", about or self._about_page, otherwise=("", ""))
        self.overlay.dress(self._live["help_title"], text=letters.plain(letters.wrap(title, HELP_ROOM, 20)))
        self.overlay.dress(self._live["help"], text=letters.plain("\n\n".join(letters.wrap(part, HELP_ROOM, 16) for part in body.split("\n\n"))))
        colours = bands(getattr(about, "look", ""))
        for half, moment in enumerate(("noon", "night")):
            self.overlay.dress(self._live[f"sky{half}"], text=letters.plain(self.d.t("moment." + moment)) if colours else "")
            for band in range(3):
                self.overlay.dress(self._live[f"sky{half}{band}"], colours[3 * half + band] if colours else COLUMN)

    # --- arrow keys and controller ----------------------------------------------------------------------------------------------------
    def _listen(self, pc: Any, now: float, held: Callable[[str], bool]) -> bool:
        """True when something was pressed that drew the window anew."""
        down = {key for key in (*ARROWS, *PRESS, *TAB_KEYS) if held(key)}
        new_keys, self._down = down - self._down, down
        if self.question is None:
            for key in new_keys & set(TAB_KEYS):
                self.tab = TABS[(TABS.index(self.tab) + TAB_KEYS[key]) % len(TABS)]
                self._chosen = None
                self._do(pc, lambda: None, now)
                return True
        for key in new_keys & set(ARROWS):
            self._move(*ARROWS[key], now)
        chosen = self._at_choice()
        holds = chosen.hold if chosen is not None and down & set(PRESS) else 0                   # in every look: the key or the choice may have gone
        if holds != self._key_holds:
            self._key_holds = holds
            if self._pressed is None and self._wind(pc, holds, now):
                return True
        if chosen is None or chosen.hold:
            return False
        if new_keys & set(PRESS) and chosen.action is not None:
            self._do(pc, chosen.action, now)
            return True
        return False

    def _at_choice(self) -> _Button | None:
        if self._chosen is None or not self.buttons:
            return None
        x, y = self._chosen
        return min(self.buttons, key=lambda b: abs(b.centre[0] - x) + abs(b.centre[1] - y))

    def _move(self, dx: int, dy: int, now: float) -> None:
        """The nearest button in this direction: first in the same row or column, then, sideways counting three times, any other."""
        here = self._at_choice()
        if here is None:
            best = next((b for b in self.buttons if b.label == self.d.t("tab." + self.tab)), self.buttons[0])
        else:
            def way(button: _Button) -> tuple[float, float]:
                x, y = button.centre[0] - here.centre[0], button.centre[1] - here.centre[1]
                return x * dx + y * dy, abs(x * dy) + abs(y * dx)

            def beside(button: _Button) -> bool:
                a, b = button.box, here.box
                return a.y < b.y + b.h and b.y < a.y + a.h if dx else a.x < b.x + b.w and b.x < a.x + a.w

            ahead = [b for b in self.buttons if way(b)[0] > 4]
            if not ahead:
                return
            line = [b for b in ahead if beside(b)]
            best = min(line, key=way) if line else min(ahead, key=lambda b: way(b)[0] + 3 * way(b)[1])
        self._chosen, self._used_at = best.centre, now
        self._light(best, now)

    # --- the sun on the time bar ------------------------------------------------------------------------------------------------------
    def _sun(self, pc: Any, now: float) -> None:
        """The slider over the time bar: the player moves it, the sun follows at once."""
        if (slider := self._live["slider"]()) is None or self.question is not None:
            return
        value = float(slider.GetValue())
        if abs(value - self._shown_hour) > 0.02:
            self._shown_hour, self._used_at = value, now
            question = self.d.rules.time(value)   # at every place: the way may lead past the end of a loop, or into the night
            if question.changes and s.ask_first.value:
                self._dragged_at = None
                self.d.drag(None)
                self._do(pc, lambda: self.ask(question), now)                  # a clock that would not stay there: ask before it moves
                return
            self.d.make_way(question)
            self._dragged_at = now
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

    # --- the bricks -------------------------------------------------------------------------------------------------------------------
    def _button(self, x: float, y: float, w: float, h: float, label: str, action: Callable[[], None] | None, about: About | None = None, *,
                on: bool = False, size: int = 17, sub: str = "", stripe: Rgb | None = None, faint: bool = False, hold: int = 0,
                fill: Rgb | None = None, note: str = "", tail: float = 0) -> None:
        """``sub``: a second, smaller line below the label. ``note``: a few small letters at the right edge. ``tail``: room kept free there."""
        fill = AMBER if on else fill or FIELD
        box = self._box(x, y, w, h, fill)
        left, tint = 15 if stripe is not None else 11, INK if on else GREY if faint else WHITE
        if note:
            tail = letters.width(note) * 13 + 6
            self._text(x + w - tail - 6, y + (h - 13 * letters.LINE) / 2, tail + 4, 18, note, 13, INK if on else GREY)
        room = w - left - 8 - tail
        if stripe is not None:
            self._box(x, y, 5, h, stripe, 3)
        if sub:
            lines = letters.wrap(sub, room, size - 4)
            top = y + (h - size * letters.LINE - letters.height(lines, size - 4)) / 2
            self._text(x + left, top, room, size * 1.4, label, letters.fit(label, room, size), tint, BOLD)
            self._text(x + left, top + size * letters.LINE, room, letters.height(lines, size - 4), lines, size - 4, INK if on else GREY)
        elif label:
            lines, fitting = letters.into(label, room, h - 2, size)
            high = letters.height(lines, fitting)
            self._text(x + left, y + (h - high) / 2, room, high, lines, fitting, tint)
        control = self._add(Part("Button" if hold else "CheckBox", 5, x, y, w, h))
        hot = (AMBER_HOT if on else FIELD_HOT) if action is not None or hold else fill
        self.buttons.append(_Button(control, box, fill, hot, action, hold, label, (x + w / 2, y + h / 2), about))

    def _tick(self, x: float, y: float, w: float, h: float, label: str, on: bool, action: Callable[[], None], about: About) -> None:
        """A switch without words: a bright field is on, a dark one off. ``label`` is its name for whoever reads the list of buttons."""
        box = self._box(x, y, w, h, FIELD)
        self._box(x + (w - 18) / 2, y + (h - 18) / 2, 18, 18, AMBER if on else PANEL, 3)
        self.buttons.append(_Button(self._add(Part("CheckBox", 5, x, y, w, h)), box, FIELD, FIELD_HOT, action, 0, label, (x + w / 2, y + h / 2), about))

    def _add(self, part: Part) -> Part:
        self._parts.append(part)
        return part

    def _box(self, x: float, y: float, w: float, h: float, tint: tuple[float, ...], layer: int = 2) -> Part:
        return self._add(Part("Border", layer, x, y, w, h, tint))

    def _text(self, x: float, y: float, w: float, h: float, value: str, size: int, tint: Rgb, face: str = MEDIUM) -> Part:
        return self._add(Part("TextBlock", 4, x, y, w, h, tint, letters.plain(value), size, face))

    def _label(self, x: float, y: float, w: float, value: str, size: int = 16, tint: Rgb = GREY, face: str = MEDIUM) -> Part:
        """One line, smaller when it does not go in."""
        fitting = letters.fit(value, w, size)
        return self._text(x, y + (size - fitting) * letters.LINE / 2, w, fitting * 1.5, value, fitting, tint, face)

    def _lines(self, x: float, y: float, w: float, value: str, size: int = 15, tint: Rgb = GREY) -> float:
        """As many lines as it needs; gives the place below them."""
        lines = letters.wrap(value, w, size)
        self._text(x, y, w, letters.height(lines, size), lines, size, tint)
        return y + letters.height(lines, size)

    # --- the window -------------------------------------------------------------------------------------------------------------------
    def _draw(self, pc: Any) -> None:
        if self.overlay is None:
            self.overlay, self._shown_hour = Stage(pc, 1000), 0.0            # a new slider stands at 0
        self.overlay.begun = time.perf_counter()
        lit, self._drawn_state = self._hot.centre if self._hot is not None else None, self._state()
        held = self._pressed.hold if self._pressed is not None else 0
        self.buttons, self._hot, self._asked_up_to = [], None, 0
        self._parts = frame = []
        self._frame()
        always = len(self.buttons)                # those of the frame mean the same on every page
        self._parts = content = []
        getattr(self, "_page_" + self.tab)()
        self._parts = top = []
        if self.question is not None:
            self.buttons, always = [], 0          # what lies below the question cannot be clicked
            self._page_question(self.question)
        self.overlay.present(frame, self.tab, content, top)
        self._pressed = next((b for b in self.buttons if held and b.hold == held), None)         # the hand is still on it
        if held and self._pressed is None:
            self.d.clock.scrub = 0
        place = self.tab, self.question, self.group, self.theme, self.tickets_of, self.region
        self._sweep = [b for i, b in enumerate(self.buttons) if b.action is not None and (was := b.widget.seat.means) and (i >= always and place != self._place or was != b.label)]
        for button in self.buttons:               # one that does nothing is never asked whether it is ticked: it may be, when it gets something to do
            button.widget.seat.means = button.label if button.action is not None else f"({button.label})"
        self._place = place
        self._refresh()
        chosen = self._at_choice() or next((b for b in self.buttons if b.centre == lit), None)
        self._light(chosen, self._used_at)
        if chosen is None:
            self._explain(None)

    def _state(self) -> tuple[Any, ...]:
        """What the pages show and what changes without a click: a key was pressed, a story begins, the lottery draws, the host walks into
        another region."""
        d = self.d
        return (d.ready, d.mode, d.look, d.ruling, d.place, d.file, d.teller.story if d.teller.telling else None, *(option.value for option in s.SHOWN),
                d.stands_at() if s.freeze.value else "", d.t.language, d.deciding_time(), d.other_half() if self.tab == "start" else 0, d.lottery_left() if self.tab == "start" and s.lottery_on.value else 0,
                d.minutes_left() if self.tab in ("start", "stories") else 0, self.tab in ("start", "stories") and d.nothing_to_tell, self.updates.state)

    def _status(self) -> str:
        return self._said if self._drawn_at < self._said_until else letters.plain(self.d.status())
