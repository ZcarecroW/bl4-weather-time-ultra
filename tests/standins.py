"""Stand-ins for unrealsdk, mods_base and a small part of the game: enough to run the logic of a mod without the game.

``Game(folder)`` loads the mod fresh into a new world, ``frame()`` runs frames in the order of the game, ``press()`` a key.
The camera follows the skill bl4m-sdk, third-person-camera.md: a stack of modes (Push moves to the top, Pop removes by
name, every other request empties the stack); its offsets are cleared before the animation updates and used after them.
"""

from __future__ import annotations

import importlib
import sys
import time
import types
from pathlib import Path
from types import SimpleNamespace as Obj
from typing import Any

TICK = "/Script/Engine.CameraModifier:BlueprintModifyCamera"
ANIMATION = "/Script/Engine.AnimInstance:BlueprintUpdateAnimation"
WIDGET_TICK = "/Script/GbxUIUMG.GbxUIUMGTickWidget:BP_TickWidget"
FRAME_SECONDS = 0.016


class Thing:
    """An object of the game: an address and a class."""
    _count = 0

    def __init__(self, cls: str = "", **fields: Any) -> None:
        Thing._count += 1
        self._number, self.Class = Thing._count, Obj(Name=cls, _inherits=lambda other: cls == other)
        self.__dict__.update(fields)

    def _get_address(self) -> int:
        return self._number


class Freed:
    """What is left of an object that the game has thrown away. Touching it ends the real game."""

    def __getattribute__(self, name: str) -> Any:
        raise MemoryError(f"the game had already freed this object ({name})")

    __setattr__ = __getattribute__


def free(thing: Any) -> None:
    thing.__class__ = Freed


class WeakPointer:
    def __init__(self, obj: Any = None) -> None:
        self._obj = obj

    def __call__(self) -> Any:
        return None if type(self._obj) is Freed else self._obj

    def replace(self, obj: Any) -> None:
        self._obj = obj


class Block:
    """Return value of a PRE hook that stops the function."""


# ---------------------------------------------------------------- hooks
HOOKS: dict[tuple[str, str], list[Any]] = {}
ERRORS: list[str] = []
"""Lines of logging.error; a test should end with an empty list."""


def call(path: str, obj: Any, args: Any = None, original: Any = None) -> None:
    """A UFunction call: PRE hooks, the function unless one of them blocks it, POST hooks."""
    args = args or Obj()

    def func(*values: Any) -> None:
        call(path, obj, Obj(**dict(zip(vars(args), values, strict=True))), original)

    if Block in [hook(obj, args, None, func) for hook in list(HOOKS.get((path, "PRE"), []))]:
        return
    if original:
        original(args)
    for hook in list(HOOKS.get((path, "POST"), [])):
        hook(obj, args, None, func)


class HookType:
    def __init__(self, function: Any, path: str, kind: str) -> None:
        self.function, self.key = function, (path, kind)

    def __call__(self, *args: Any) -> Any:
        return self.function(*args)

    def enable(self) -> None:
        if not self.get_active_count():
            HOOKS.setdefault(self.key, []).append(self)

    def disable(self) -> None:
        if self.get_active_count():
            HOOKS[self.key].remove(self)

    def get_active_count(self) -> int:
        return HOOKS.get(self.key, []).count(self)


# ---------------------------------------------------------------- the game
def vector() -> Obj:
    return Obj(X=0.0, Y=0.0, Z=0.0)


class Camera(Thing):
    """PlayerCameraManager with the stack of camera modes. ``calls`` lists every Push."""

    def __init__(self) -> None:
        super().__init__("PlayerCameraManager", stack=[], calls=[])
        self.CameraModeInputs = Obj(CurrentTime=0.0)
        self.CameraModeState = Obj(bIsTransitioning=False, DefaultFOV=90.0)
        self.clear()

    def clear(self) -> None:
        self.CameraModeState.CameraLocationOffset, self.CameraModeState.BaseFOVOffset = vector(), 0.0

    def GetActorCameraMode(self, _pawn: Any) -> str:
        return self.stack[-1] if self.stack else "Default"

    def PushActorCameraMode(self, pawn: Any, mode: str, *_rest: Any) -> None:
        self.calls.append(mode)
        self.PopActorCameraMode(pawn, mode)
        self.stack.append(mode)

    def PopActorCameraMode(self, _pawn: Any, mode: str, *_rest: Any) -> None:
        found = [index for index, name in enumerate(self.stack) if name.casefold() == mode.casefold()]
        if found:
            del self.stack[found[-1]]

    def set(self, mode: str) -> None:
        self.stack = [] if mode == "Default" else [mode]


class Controller(Thing):
    """The local player. ``CameraTransition`` and ``ServerCamera`` pass the hooks like the game's own requests."""

    def __init__(self, authority: bool) -> None:
        super().__init__("OakPlayerController", PlayerCameraManager=Camera(), Pawn=None, bShowMouseCursor=False,
                         ignored_look=0, ignored_move=0)
        self.HasAuthority = lambda: authority

    def SetIgnoreLookInput(self, on: bool) -> None:
        """A counter in the game: every True needs one False."""
        self.ignored_look += 1 if on else -1

    def SetIgnoreMoveInput(self, on: bool) -> None:
        self.ignored_move += 1 if on else -1

    @property
    def OakCharacter(self) -> Any:
        return self.Pawn if self.Pawn is not None and self.Pawn.Class.Name == "OakCharacter" else None

    def CameraTransition(self, mode: str, transition: str = "None", blend: float = 0.0, teleport: bool = False,
                         reset: bool = False) -> None:
        args = Obj(NewMode=mode, Transition=transition, BlendTimeOverride=blend, bTeleport=teleport, bForceResetMode=reset)
        call("/Script/OakGame.OakPlayerController:ServerCameraTransition", self, args,
             lambda sent: self.PlayerCameraManager.set(sent.NewMode))

    def ServerCamera(self, mode: str) -> None:
        call("/Script/Engine.PlayerController:ServerCamera", self, Obj(NewMode=mode),
             lambda sent: self.PlayerCameraManager.set(sent.NewMode))


def character() -> Thing:
    """The player's body with a weapon of 2x zoom in the hand."""
    body = Thing("AnimInstance")
    zoom = Thing("WeaponBehavior_Zoom", ZoomFOVScale=Obj(Value=0.5))
    movement = Thing("OakCharacterMovementComponent", Velocity=vector(), bIsSprinting=False, MinAnalogWalkSpeed=0.0,
                     LadderAnimState=Obj(CurrentType=0), LadderState=Obj(CurrentClimbable=None))
    return Thing("OakCharacter", body=body, Mesh=Obj(GetAnimInstance=lambda: body), CharacterMovement=movement,
                 ZoomState=Obj(State=0, bWantsToZoom=False),
                 ActiveWeapons=Obj(Slots=[Obj(Weapon=Obj(behaviors=[None, zoom]))]))


class Library(Thing):
    """Default object of a function library: every function does nothing, except the ones with an answer here."""
    def GetVectorParameterValue(self, _ctx: Any, _collection: Any, name: str) -> Any:
        """The numbers of the materials, as the game ships them, below a clear sky."""
        return Obj(**dict(zip("RGBA", {"Snow Masking Controls": (0.66, -0.4, 1.5, 1.5), "Sand Masking Controls": (0.66, -0.4, 4.0, 2.0),
                                          "Weather Oclcusion Type Controls": (3000.0, 1500.0, 0.0, 0.0)}.get(name, (0.5,) * 4), strict=True)))

    def GetScalarParameterValue(self, _ctx: Any, _collection: Any, name: str) -> float:
        return {"OcclusionOffset": -500.0}.get(name, 0.0)

    ANSWERS = {"GetViewportSize": Obj(X=1920.0, Y=1080.0), "GetViewportScale": 1.0, "HasUIState": True}

    def __getattr__(self, name: str) -> Any:
        if not name[:1].isupper():
            raise AttributeError(name)
        subsystem = name.startswith("GetLocalPlayerSubSystem")
        return lambda *_args: self if subsystem else self.ANSWERS.get(name)


class ClassPath(str):
    """What find_object and find_class give: the short name of the class."""

    @property
    def ClassDefaultObject(self) -> Library:
        return Library(self)


class Widget(Thing):
    """Any UMG object. Set... and Add... are accepted; what a test needs is kept: shown, in_view, children, Text. A test
    presses a button with ``pressed`` and ``hovered``."""

    def __init__(self, cls: str, _outer: Any, name: str | None = None) -> None:
        super().__init__(cls, Name=name, shown=None, in_view=False, children=[], Text="", Font=Obj(Size=24.0),
                         WidgetStyle=Obj(TextStyle=Obj(Font=Obj(Size=24.0))), pressed=False, hovered=False)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("Set"):
            return lambda *_args: None
        raise AttributeError(name)

    def SetVisibility(self, value: int) -> None:
        self.shown = value

    def SetText(self, value: str) -> None:
        self.Text = value

    def GetText(self) -> str:
        return self.Text

    def IsPressed(self) -> bool:
        return self.pressed

    def IsHovered(self) -> bool:
        return self.hovered

    def all_children(self) -> list[Widget]:
        """Everything in a UserWidget."""
        found, waiting = [], [self.WidgetTree.RootWidget]
        while waiting:
            found.append(widget := waiting.pop())
            waiting += widget.children
        return found

    def AddToViewport(self, _layer: int) -> None:
        self.in_view = True
        CURRENT.game.widgets.append(self)

    def RemoveFromParent(self) -> None:
        self.in_view = False

    def AddChild(self, child: Widget) -> Widget:
        self.children.append(child)
        child.Slot = Widget("PanelSlot", self)
        return child.Slot

    AddChildToCanvas = AddChild


# ---------------------------------------------------------------- mods_base
class Option:
    def __init__(self, identifier: str, value: Any = None, *rest: Any, display_name: str | None = None, description: str = "",
                 is_hidden: bool = False, on_press: Any = None, **named: Any) -> None:
        self.identifier, self.display_name = identifier, display_name or identifier
        self.value = self.default_value = value
        self.description, self.is_hidden, self.on_press = description, is_hidden, on_press
        self.setup(*rest, **named)

    def setup(self) -> None: ...


class BoolOption(Option): ...


class HiddenOption(Option): ...


class ButtonOption(Option): ...


class SliderOption(Option):
    def setup(self, min_value: float, max_value: float, step: float = 1, is_integer: bool = True) -> None:
        self.min_value, self.max_value, self.step, self.is_integer = min_value, max_value, step, is_integer


class SpinnerOption(Option):
    def setup(self, choices: list[str], wrap_enabled: bool = False) -> None:
        self.choices, self.wrap_enabled = choices, wrap_enabled


class DropdownOption(Option):
    def setup(self, choices: list[str]) -> None:
        self.choices = choices


class KeybindOption(Option):
    def setup(self, is_rebindable: bool = True) -> None:
        self.is_rebindable = is_rebindable


class GroupedOption(Option):
    def __init__(self, identifier: str, children: list[Option], **named: Any) -> None:
        super().__init__(identifier, **named)
        self.children = children


class NestedOption(GroupedOption): ...


class Keybind:
    def __init__(self, identifier: str, key: str | None, callback: Any) -> None:
        self.identifier, self.key, self.callback = identifier, key, callback

    def __call__(self) -> Any:
        return self.callback()


def keybind(identifier: str, key: str | None = None, callback: Any = None, **_named: Any) -> Any:
    return Keybind(identifier, key, callback) if callback else lambda function: Keybind(identifier, key, function)


class Mod:
    """``saves`` counts save_settings(). disable(hooks_first=False) tries the other order, which no document rules out."""

    def __init__(self, *, options: Any = (), keybinds: Any = (), hooks: Any = (), commands: Any = (), on_enable: Any = None,
                 on_disable: Any = None, **_named: Any) -> None:
        self.options, self.keybinds, self.hooks, self.commands = options, keybinds, hooks, commands
        self.on_enable, self.on_disable, self.saves = on_enable, on_disable, 0

    def iter_display_options(self) -> Any:
        """New KeybindOption objects in every call, as in the SDK."""
        yield from self.options
        if self.keybinds:
            yield GroupedOption("Keybinds", [KeybindOption(bind.identifier, bind.key) for bind in self.keybinds])

    def save_settings(self) -> None:
        self.saves += 1

    def enable(self) -> None:
        for hook in self.hooks:
            hook.enable()
        if self.on_enable:
            self.on_enable()

    def disable(self, hooks_first: bool = True) -> None:
        steps = [lambda: [hook.disable() for hook in self.hooks], self.on_disable or (lambda: None)]
        for step in steps if hooks_first else reversed(steps):
            step()


# ---------------------------------------------------------------- one run
CURRENT = Obj(game=None)


def _modules(settings: Path) -> dict[str, types.ModuleType]:
    def module(name: str, **content: Any) -> types.ModuleType:
        result = types.ModuleType(name)
        result.__dict__.update(content)
        return result

    def add_hook(path: str, kind: str, identifier: str, function: Any) -> None:
        hook = HookType(function, path, kind)
        hook.identifier = identifier
        hook.enable()

    def remove_hook(path: str, kind: str, identifier: str) -> None:
        HOOKS[path, kind] = [hook for hook in HOOKS.get((path, kind), []) if getattr(hook, "identifier", "") != identifier]

    hooks = module("unrealsdk.hooks", Block=Block, Type=Obj(PRE="PRE", POST="POST"), add_hook=add_hook, remove_hook=remove_hook)
    unreal = module("unrealsdk.unreal", WeakPointer=WeakPointer, UObject=Thing, WrappedStruct=Obj, BoundFunction=object)
    logging = Obj(error=ERRORS.append, warning=print, info=lambda *_args: None)
    sdk = module("unrealsdk", hooks=hooks, unreal=unreal, logging=logging,
                 find_class=lambda name: ClassPath(name.rpartition(".")[2]),
                 find_object=lambda _cls, path: ClassPath(path.rpartition(".")[2]),
                 make_struct=lambda _name, **fields: Obj(**fields), construct_object=Widget)
    base = module("mods_base", BoolOption=BoolOption, HiddenOption=HiddenOption, ButtonOption=ButtonOption, SliderOption=SliderOption,
                  SpinnerOption=SpinnerOption, DropdownOption=DropdownOption, KeybindOption=KeybindOption, GroupedOption=GroupedOption,
                  NestedOption=NestedOption, SETTINGS_DIR=settings, html_to_plain_text=str, keybind=keybind,
                  ENGINE=Obj(GameViewport=Obj(World=None)), build_mod=lambda **named: Mod(**named),
                  hook=lambda path, kind="PRE", **_named: lambda function: HookType(function, path, kind),
                  get_pc=lambda **_named: CURRENT.game.pc)
    return {item.__name__: item for item in (sdk, hooks, unreal, base)}


class Game:
    """A new world with the mod of ``folder`` freshly loaded and enabled."""

    def __init__(self, folder: Path, authority: bool = True) -> None:
        HOOKS.clear()
        ERRORS.clear()
        CURRENT.game = self
        self.widgets: list[Widget] = []
        self.travel(authority)
        self._now = 100.0
        self._name = folder.name
        for loaded in [name for name in sys.modules if name.partition(".")[0] == self._name]:
            del sys.modules[loaded]
        sys.modules.update(_modules(folder / "tests" / "no_such_game" / "sdk_mods" / "settings"))
        if str(folder.parent) not in sys.path:
            sys.path.append(str(folder.parent))
        self.package = importlib.import_module(self._name)
        self._own_clock()
        self.mod: Mod = self.package.mod
        self.mod.enable()

    def _own_clock(self) -> None:
        """Frames, not the real clock, move time.perf_counter() inside the mod."""
        clock = types.ModuleType("time")
        clock.__dict__.update(vars(time), perf_counter=lambda: self._now)
        for name, loaded in sys.modules.items():
            if name.partition(".")[0] == self._name and getattr(loaded, "time", None) is time:
                loaded.time = clock

    def part(self, name: str) -> types.ModuleType:
        """A module of the mod."""
        return importlib.import_module(f"{self._name}.{name}")

    def travel(self, authority: bool = True) -> None:
        """New map: controller, camera and body are new objects."""
        self.pc = Controller(authority)
        self.pc.Pawn = character()

    @property
    def camera(self) -> Camera:
        return self.pc.PlayerCameraManager

    @property
    def mode(self) -> str:
        return self.camera.GetActorCameraMode(self.pc.Pawn)

    def press(self, key: str) -> None:
        """Every keybind with this key or identifier."""
        found = [bind for bind in self.mod.keybinds if key in (bind.key, bind.identifier)]
        if not found:
            raise KeyError(key)
        for bind in found:
            bind()

    def frame(self, count: int = 1) -> tuple[float, float, float, float]:
        """Runs frames. Returns what the view of the last one uses: offset x, y, z and field of view offset."""
        used = (0.0, 0.0, 0.0, 0.0)
        for _ in range(count):
            self._now += FRAME_SECONDS
            self.camera.clear()
            for body in (Thing("AnimInstance"), getattr(self.pc.Pawn, "body", None)):  # a stranger's body first
                if body is not None:
                    call(ANIMATION, body)
            state = self.camera.CameraModeState
            used = (*vars(state.CameraLocationOffset).values(), state.BaseFOVOffset)
            self.camera.CameraModeInputs.CurrentTime += FRAME_SECONDS
            for _modifier in range(3):
                call(TICK, Thing("CameraModifier"))
            call(WIDGET_TICK, Thing("GbxUIUMGTickWidget"))
        return used
