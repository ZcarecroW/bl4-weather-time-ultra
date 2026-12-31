"""A co-op session without the game: one host with the mod, guests without it, and the rules of the network between them.

The rules are those read in the game's code (docs/how-it-works.md):
- every machine has a sky of its own, which counts the time by itself unless ``bTimeOfDayPaused`` is set there;
- ``TimeOfDay`` is compared with what was sent last whenever the actor sends; pause flag, weather list and base skies are push-model:
  they are only sent after the game's own functions marked them;
- the actor sends when somebody calls ForceNetUpdate;
- the "cinematic" time is known to nobody but the machine it is set on, and stops the clock there;
- a jump of the clock draws a new weather; an unknown weather layer is ignored;
- a change of weather is a curve over the TIME OF DAY (class Blend): it goes on while the clock goes on, and not otherwise;
- the light that the sky throws on the world is a picture of its own (class Light), renewed only on demand;
- what lies on the ground is worked out by the materials from the numbers of the sky (surface.py), on every machine for itself.
"""

from __future__ import annotations

import json
import re
import struct
import sys
import types
from pathlib import Path
from types import SimpleNamespace as Obj
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import standins  # noqa: E402
import surface  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "src" / "weather_time_ultra"
DAY = 6730.0
GRASS, SNOW, BURN = "Grasslands_Default_Cycle", "Mountains_Default_Cycle", "Shattered_Lands_Default_Cycle"


class Struct(Obj):
    """A struct of the SDK. Every bool is a bit field here, so the mod's set_flag takes the plain way."""
    _type = Obj(_find_prop=lambda _name: Obj(FieldMask=0))


class Light:
    """The light of the sky on the world, as the renderer of the game makes it (142f8f540): only while a request is open, spread over 17
    frames. A request that comes meanwhile changes nothing and is gone with the end of the round. And the sky that a round uses was
    looked at when the round before ended: the world is always one round behind."""
    FRAMES = 17

    def __init__(self, sky: Any) -> None:
        self.seen = self._looked_at = sky             # what lights the world; what the next round will use
        self.wanted, self._frame, self.rounds = False, 0, 0

    def frame(self, sky: Any) -> None:
        if not self.wanted:
            return
        self._frame += 1
        if self._frame == self.FRAMES:
            self.seen, self._looked_at, self.wanted, self._frame = self._looked_at, sky, False, 0
            self.rounds += 1


class Blend:
    """One weather on its way, as the game does it [143c26eb0, 14184261a, 140f3fd67]. Each value of the sky gets two marks on its curve over
    the day: the old value at the time it is now, the new one at now + seconds / length of the day. What one sees is the curve at the time
    of the moment. Beside that a timer counts real seconds: when it is over the marks go, and the new value is there, wherever the clock is.
    So at normal speed it is soft. A clock that stands or crawls makes it snap at the end, a fast one makes it short, a jump ends it, and
    before the first mark lies the old value. The next weather only begins when the timer of the one before is over."""

    def __init__(self, old: dict[str, float], new: str, now: float, seconds: float) -> None:
        self.old, self.new, self.begun, self.span, self.left = old, new, now, max(seconds, 1e-6) / DAY, seconds

    def share(self, now: float) -> float:
        way = (now - self.begun + 0.5) % 1.0 - 0.5
        return 1.0 if self.left <= 0.0 or way >= self.span else max(way / self.span, 0.0)

    def seen(self, now: float) -> dict[str, float]:
        """How much of each weather is in the picture."""
        share = self.share(now)
        found = {layer: part * (1.0 - share) for layer, part in self.old.items()}
        found[self.new] = found.get(self.new, 0.0) + share
        return {layer: part for layer, part in found.items() if part > 1e-6}


class Sky:
    """Subsystem and actor of one machine."""
    LIGHT_AFTER = 15.0 / 1440.0                       # SkyLightEnvMapUpdateFrequency: 15 minutes of the game's day

    def __init__(self, layers: set[str], authority: bool, time: float = 0.3, sky: str = "ToD_World_P") -> None:
        self.layers, self.authority, self.sky = {name.casefold() for name in layers}, authority, sky
        self.now = self.TimeOfDay = time
        self.bTimeOfDayPaused = self.bUseCinematicTimeOfDay = False
        self.bEnableWeather = True
        self.CinematicTimeOfDay = 0.0
        self.weather: dict[str, str] = {}         # base sky -> layer on the screen
        self.bases: dict[str, str] = {}           # zone -> base sky put over it
        self.names: dict[str, str] = {}           # zone -> its name in the list of those
        self.listed: dict[str, str] = {}          # WorldWeatherData of the actor
        self.held: set[str] = set()               # base skies whose list is held by a wish without an end
        self.lots: set[str] = set()               # and those whose weather the game itself has drawn by lot
        self.dirty: set[str] = set()
        self.sent: list[dict[str, Any]] = []
        self._sent_time: float | None = None
        self.guests: list[Sky] = []
        self.pc = FriendsController()
        self.draws = self.updates = self.disturbed = 0
        self.fades: dict[str, float] = {}
        self.log: list[tuple[str, str]] = []
        self.asked: list[tuple[str, Any]] = []    # weathers that were asked for and not begun yet
        self.picture: dict[str, str] = {}         # what the player really sees when a fade is over
        self.fading: dict[str, float] = {}        # base sky -> seconds left
        self.gap = self.longest_gap = 0.0         # seconds without a new picture during a fade
        self.blends: dict[str, Blend] = {}        # base sky -> the weather that is on its way, or was the last to arrive
        self.next: dict[str, tuple[str, float]] = {}                         # and the one that waits for its end
        self.fresh: set[str] = set()              # base skies whose weather begins in this very frame
        self.mix: dict[str, dict[str, float]] = {}                           # what is in the picture now
        self.leaps: list[tuple[float, str, str]] = []                        # (how much of it changed from one picture to the next, base, new)
        self._cut = False                         # a jump of the clock is a cut in any case
        self.materials = dict(surface.SHIPPED)    # the numbers of this machine's running map
        self.shown = self._look()                 # what the sky looks like on the screen
        self.light, self._lit_at = Light(self.shown), time

    def _look(self) -> tuple[Any, ...]:
        return self.now, tuple(sorted((base, *(f"{layer} {part:.2f}" for layer, part in sorted(self._mix(base).items()))) for base in self.weather))

    def _mix(self, base: str) -> dict[str, float]:
        return self.blends[base].seen(self.now) if base in self.blends else {self.weather.get(base, ""): 1.0}

    def _begin(self, base: str, layer: str, fade: float) -> None:
        if base in self.blends and self.blends[base].left > 0.0 and base not in self.fresh:
            self.next[base] = layer, fade         # only one after another. But two in one frame count as one: the game looks at its list once a frame
        elif self.blends[base].new != layer if base in self.blends else True:
            self.blends[base] = Blend(self.mix.get(base, {"": 1.0}), layer, self.now, fade)
            self.fresh.add(base)

    @property
    def worst_leap(self) -> float:
        """The largest change of the weather from one picture to the next: 1 is a cut."""
        return max((leap[0] for leap in self.leaps), default=0.0)

    @property
    def light_is_right(self) -> bool:
        """The world is lit by the sky one sees: the same weather, and the same time, as exactly as the game itself takes it: a clock that
        runs is up to two rounds of 15 minutes ahead of the light."""
        apart = abs((self.light.seen[0] - self.shown[0] + 0.5) % 1.0 - 0.5)
        seen, shown = (tuple(row for row in look[1] if self.over is None or row[0] in self.over()) for look in (self.light.seen, self.shown))
        return apart < (1.0 if self.bTimeOfDayPaused else 31.0) / 1440.0 and seen == shown

    over: Any = None                              # the base skies that lie over a zone now; a weather of another one arrives unseen

    def tick(self, seconds: float) -> None:
        self._tick(seconds)
        self.light.frame(self.shown)

    def _tick(self, seconds: float) -> None:
        self._carry_out()
        self.fresh.clear()
        before, self.fading = self.fading, {base: left - seconds for base, left in self.fading.items()}
        for base, blend in list(self.blends.items()):
            blend.left -= seconds
            if blend.left <= 0.0 and base in self.next:
                layer, fade = self.next.pop(base)
                there = blend.seen(self.now)      # the marks go: whatever was missing comes at once
                missing = 1.0 - self.mix.get(base, there).get(blend.new, 0.0)
                if missing > 0.02:
                    self.leaps.append((missing, base, blend.new))
                self.mix[base] = there
                self._begin(base, layer, fade)
        if any(left > 0 >= self.fading[base] for base, left in before.items()):
            self.ask_for_light(True)              # 143c26eb0: the new clouds have arrived, on every machine
        self.gap += seconds
        if any(left > 0 for left in self.fading.values()):
            self.longest_gap = max(self.longest_gap, self.gap)
        if self.bUseCinematicTimeOfDay:
            return
        if not self.bTimeOfDayPaused:
            self.now = (self.now + seconds / DAY) % 1.0
            self.draw()
        self.TimeOfDay = self.now

    def draw(self) -> None:
        self.disturbed += self.bUseCinematicTimeOfDay                        # the light of a cutscene is painted over
        self.gap = 0.0
        for base in self.weather:
            now, was = self._mix(base), self.mix.get(base)
            if was is not None and not self._cut and (leap := sum(abs(now.get(layer, 0.0) - was.get(layer, 0.0)) for layer in {*now, *was}) / 2) > 0.02:
                self.leaps.append((leap, base, self.blends[base].new if base in self.blends else ""))
            self.mix[base] = now
        self._cut = False
        for base, layer in self.weather.items():
            if self.fading.get(base, 0.0) <= 0.0:
                self.picture[base] = layer
        if (look := self._look()) != self.shown:  # some value has changed: only then the game thinks of the light
            values, self.shown = 20 if look[1] != self.shown[1] else 2, look
            for _ in range(values):
                self.ask_for_light(False)

    def ask_for_light(self, force: bool) -> None:
        """140fa3984. A forced request is repeated with every 64th value that changes, four times."""
        if force:
            self._repeat = 257
        if self._repeat:
            self._repeat -= 1
            force = force or self._repeat % 64 == 0
        if force or self.TimeOfDay - self._lit_at >= self.LIGHT_AFTER or self.TimeOfDay < self._lit_at:
            self.light.wanted, self._lit_at = True, self.TimeOfDay

    _repeat = 0

    @property
    def seen_time(self) -> float:
        return self.CinematicTimeOfDay if self.bUseCinematicTimeOfDay else self.now

    # functions of the game, host only where the game says so
    def jump(self, time: float) -> None:
        self.now, self._cut = time, True
        self.draw()
        self.held.clear()
        if self.authority:                        # the forecast draws again
            self.draws += 1
            for base in list(self.weather):
                self._show(base, "G_Clear" if self.draws % 2 else "G_Rain_Light")
                self.lots.add(base)

    def pause(self, on: bool) -> None:
        if self.authority and self.bTimeOfDayPaused != on:
            self.bTimeOfDayPaused = on
            self.dirty.add("pause")
            self.ForceNetUpdate()

    def _show(self, base: str, layer: str, fade: float = 30.0) -> None:
        self.weather[base] = layer
        self._begin(base, layer, fade)
        self.fading[base] = fade
        self.fades[base] = fade
        self.listed[f"{self.sky}_{base}_Forecast"] = layer
        self.dirty.add("weather")

    def ask(self, base: str, forecast: Any) -> None:
        if not self.authority or forecast.layer.casefold() not in self.layers:
            return
        self.log.append((base, forecast.layer))
        self.asked.append((base, forecast))
        if not standins.CURRENT.game.paused:
            self._carry_out()

    def _carry_out(self) -> None:
        """The game does it in its next tick (143c26eb0), list and light too: while it is paused nothing of it happens."""
        while self.asked:
            base, forecast = self.asked.pop(0)
            self.ask_for_light(True)              # 1418431ec
            self._show(base, "" if forecast.bLimitDuration else forecast.layer, forecast.TransitionTime)
            (self.held.discard if forecast.bLimitDuration else self.held.add)(base)
            self.lots.discard(base)
            self.ForceNetUpdate()

    def ForceNetUpdate(self) -> None:
        self.updates += 1
        self.wants_to_send = True

    wants_to_send = False

    def send(self) -> None:
        """End of a frame."""
        if not self.wants_to_send:
            return
        self.wants_to_send = False
        packet: dict[str, Any] = {}
        if self.TimeOfDay != self._sent_time:
            packet["time"] = self._sent_time = self.TimeOfDay
        if "pause" in self.dirty:
            packet["pause"] = self.bTimeOfDayPaused
        if "weather" in self.dirty:
            packet["weather"], packet["fades"] = dict(self.listed), dict(self.fades)
        self.dirty.clear()
        for guest in self.guests:
            guest.receive(packet)

    def everything(self) -> dict[str, Any]:
        """What a player who joins gets."""
        return {"time": self.TimeOfDay, "pause": self.bTimeOfDayPaused, "weather": dict(self.listed)}

    def receive(self, packet: dict[str, Any]) -> None:
        if "pause" in packet:
            self.bTimeOfDayPaused = packet["pause"]
        if "time" in packet and packet["time"] != self.TimeOfDay:
            self.now = self.TimeOfDay = packet["time"]
            self.draw()
        for curve, layer in packet.get("weather", {}).items():
            base = curve.removeprefix(self.sky + "_").removesuffix("_Forecast")
            if not layer or layer.casefold() in self.layers:
                if self.weather.get(base) != layer:
                    self.fading[base] = packet.get("fades", {}).get(base, 5.0)
                    self._begin(base, layer, self.fading[base])
                self.weather[base] = layer        # an unknown name changes nothing


def vanilla_layers(sky: str = "tod_world_p") -> set[str]:
    text = (MOD / "catalog.py").read_text(encoding="utf-8")
    alone = types.ModuleType("wtu_alone")
    alone.__path__ = [str(MOD)]
    scope: dict[str, Any] = {"__name__": "wtu_alone.catalog", "__package__": "wtu_alone"}
    sys.modules["wtu_alone"], sys.modules["wtu_alone.catalog"] = alone, types.ModuleType("wtu_alone.catalog")
    exec(compile(text, "catalog.py", "exec"), scope)  # noqa: S102 - our own file, without the package
    return set(scope["SKIES"].get(sky, ()))


_new: set[str] = set()


def new_layers() -> set[str]:
    if not _new:
        sys.path.insert(0, str(ROOT / "pack"))
        import recipes
        _new.update(recipe.name for recipe in recipes.ALL)
    return set(_new)


def releases(*tags: str) -> bytes:
    """What GitHub answers, as far as it matters."""
    return json.dumps([{"tag_name": tag, "draft": False, "prerelease": "-" in tag, "body": "# Changes"} for tag in tags]).encode()


class Player:
    """Somebody in the list of the game: the mod may only ask whether it is still the same one."""

    def _get_address(self) -> int:
        return id(self)


class FriendsController:
    """What the host has of a friend's controller: whoever calls a Client function on it reaches the friend's PC."""

    def __init__(self) -> None:
        self.enabled, self.colour, self.alpha, self.calls = False, None, 0.0, 0
        self.strongest = 0.0

    def _get_address(self) -> int:
        return id(self)

    def ClientSetCameraFade(self, enabled: bool, colour: Any, alpha: Any, seconds: float, audio: bool, holds: bool) -> None:
        assert seconds >= 0.0 and holds and not audio and all(0.0 <= value <= 1.0 for value in (alpha.X, alpha.Y)), (alpha, seconds)
        self.enabled, self.colour, self.alpha, self.calls = enabled, (colour.R, colour.G, colour.B), alpha.Y if enabled else 0.0, self.calls + 1
        self.strongest = max(self.strongest, alpha.X, alpha.Y)


class Zone(standins.Thing):
    """WorldTimeOfDayActor or TimeOfDayVolume as Python sees it."""

    def __init__(self, cls: str, sky: Sky, base: str, box: tuple[float, float] = (0.0, 0.0)) -> None:
        super().__init__(cls, sky=sky, StartLayer=base, TimeOfDayCycleDef=Obj(_name=sky.sky), Priority=1, box=box)
        self.Name = f"{cls}_UAID_{self._number}"
        sky.names[str(self._number)] = "WorldTimeOfDayActor" if cls == "WorldTimeOfDayActor" else self.Name

    def __getattr__(self, name: str) -> Any:
        if name in ("sky", "__setstate__"):
            raise AttributeError(name)
        return getattr(self.sky, name)

    def __setattr__(self, name: str, value: Any) -> None:
        if name == "TimeOfDay":                   # a number of 32 bits in the game
            assert 0.0 <= value <= 1.0, value
            self.sky.TimeOfDay = struct.unpack("f", struct.pack("f", value))[0]
        elif name in ("bTimeOfDayPaused", "bEnableWeather"):
            setattr(self.sky, name, value)
        else:
            super().__setattr__(name, value)

    @property
    def WorldWeatherData(self) -> list[Any]:
        fades = {f"{self.sky.sky}_{base}_Forecast": fade for base, fade in self.sky.fades.items()}
        return [Obj(ForecastCurveId=curve, CurrentWeather=layer or "None", TransitionTime=fades.get(curve, 5.0)) for curve, layer in self.sky.listed.items()]

    @property
    def WorldBaseLayerOverrides(self) -> list[Any]:
        """Every base sky that was put over a zone, by the mod or by the game: a boss fight does that [148607d00, 14571d786, 140d39748]."""
        return [Obj(ZoneId=self.sky.names[number], BaseLayerOverride=base, TransitionTime=5.0) for number, base in self.sky.bases.items()]

    @property
    def SkyLightComponent(self) -> Any:
        return Obj(GbxTriggerSkyEnvMapUpdate=lambda: setattr(self.sky.light, "wanted", True))

    @property
    def base(self) -> str:
        return self.sky.bases.get(str(self._number), self.StartLayer)

    def HasAuthority(self) -> bool:
        return self.sky.authority

    def OnRep_TimeOfDay(self) -> None:
        self.sky.now = self.sky.TimeOfDay
        self.sky.draw()

    def TransitionWeatherLayer(self, forecast: Any) -> None:
        for name in ("TransitionTime", "TransitionOutTime", "MinimumDuration", "MaxDuration"):
            assert 0.0 <= getattr(forecast, name) <= 1.0e6, (name, getattr(forecast, name))
        self.sky.ask(self.base, forecast)

    def TransitionBaseLayer(self, base: str, seconds: float) -> None:
        self.sky.bases[str(self._number)] = base
        standins.CURRENT.game.base_fade = seconds

    def _get_address(self) -> int:
        return self._number

    def GetActorBounds(self, *_args: Any) -> tuple[Any, ...]:
        centre, half = self.box
        return (..., Obj(X=centre, Y=0.0, Z=0.0), Obj(X=half, Y=1e9, Z=1e9))


class Library(standins.Library):
    """Function libraries that do something in this session."""

    def GetVectorParameterValue(self, _ctx: Any, collection: Any, name: str) -> Any:
        game = standins.CURRENT.game
        assert str(collection) == "MPC_World" and name in surface.SHIPPED, (collection, name)
        value = game.kinds[0] if name == "Weather Types Global Offset" else game.sky.materials[name]
        return Obj(**dict(zip("RGBA", value, strict=True)))

    def GetScalarParameterValue(self, _ctx: Any, collection: Any, name: str) -> float:
        assert str(collection) == "MPC_World"
        return standins.CURRENT.game.kinds[3] if name == "Rain_Intensity" else standins.CURRENT.game.sky.materials[name]

    def SetVectorParameterValue(self, _ctx: Any, collection: Any, name: str, value: Any) -> None:
        assert str(collection) == "MPC_World", collection
        new = surface.single(value.R, value.G, value.B, value.A)
        if name == "Weather Oclcusion Type Controls":
            assert new[:3] == (3000.0, 1500.0, 0.0) and 0.0 <= new[3] <= 1.0, new
        else:
            assert name in ("Snow Masking Controls", "Sand Masking Controls") and -2.0 <= new[1] <= 0.0 <= new[3] <= 2.0 and new[2] > 0.0, (name, new)
        standins.CURRENT.game.lay(name, new)

    def SetScalarParameterValue(self, _ctx: Any, collection: Any, name: str, value: float) -> None:
        assert str(collection) == "MPC_World" and name == "OcclusionOffset" and -500.0 <= value <= 1000.0, (name, value)
        standins.CURRENT.game.lay(name, value)

    def GetAllActorsOfClass(self, _ctx: Any, cls: str, _out: list[Any]) -> tuple[Any, list[Any]]:
        game = standins.CURRENT.game
        if str(cls) == "PlayerController":
            return ..., [game.pc, *(guest.pc for guest in game.guests)]
        return ..., [zone for zone in game.zones if zone.Class.Name == str(cls)]

    def SetTimeOfDay(self, _ctx: Any, time: float) -> None:
        assert 0.0 <= time <= 1.0, time
        standins.CURRENT.game.sky.jump(time)      # the new sky is applied within this call
        standins.CURRENT.game._look_down(0.0)

    def PauseTimeOfDay(self, _ctx: Any) -> None:
        standins.CURRENT.game.sky.pause(True)

    def StartTimeOfDay(self, _ctx: Any) -> None:
        standins.CURRENT.game.sky.pause(False)

    def IsGamePaused(self, _ctx: Any) -> bool:
        return standins.CURRENT.game.paused

    def GetTimeOfDay(self, _ctx: Any) -> float:
        """What the sky shows, also in the photo mode, when the actor's own number stands still."""
        return standins.CURRENT.game.sky.now

    def GetCurrentLanguage(self) -> str:
        return standins.CURRENT.game.language


class ClassPath(standins.ClassPath):
    @property
    def ClassDefaultObject(self) -> Library:
        return Library(self)

    def _find(self, name: str) -> str:
        return name


# the beginning of the weather file that belongs to this version: the checksum of its content
RIGHT_FILE = bytes(28) + bytes.fromhex(re.search(r'^MARK = "(\w{40})"$', (MOD / "weather_file.py").read_text(encoding="utf-8"), re.M)[1]) + bytes(16)
SAVED: dict[str, Any] = {}
"""The settings file: identifier -> value."""


class Options:
    """Lets the options of the stand-ins save themselves, as those of the SDK do."""

    @staticmethod
    def save(_option: Any = None) -> None:
        standins.CURRENT.game.package.mod.save_settings()


def every_option(package: Any) -> list[Any]:
    found: list[Any] = []
    waiting = list(package.mod.options)
    while waiting:
        option = waiting.pop(0)
        waiting += getattr(option, "children", [])
        if type(option).__name__ not in ("GroupedOption", "ButtonOption"):
            found.append(option)
    return found


def _deregister(mod: Any) -> None:
    mod.disable()
    standins.CURRENT.game.listed = False


def _build(cls: Any = None, **named: Any) -> Any:
    """The SDK reads the settings while it builds the mod, and switches the mod on if it was on before."""
    mod = (cls or SavedMod)(**named)
    mod.load_settings()
    return mod


_original = standins._modules


def _modules(settings: Path) -> dict[str, types.ModuleType]:
    modules = _original(settings)
    sdk, base, unreal = modules["unrealsdk"], modules["mods_base"], modules["unrealsdk.unreal"]
    sdk.find_class = lambda name: ClassPath(name.rpartition(".")[2])
    sdk.find_object = lambda _cls, path: ClassPath(path.rpartition(".")[2])
    sdk.make_struct = lambda _name, **fields: Struct(**fields)
    unreal.BoundFunction = lambda name, obj: obj.IsInputKeyDown if name == "IsInputKeyDown" else lambda *_args: standins.CURRENT.game.contexts.append(name)
    base.Mod = SavedMod
    base.build_mod = _build
    base.EInputEvent = Obj(IE_Pressed=0, IE_Released=1)
    base.command = lambda name, **_named: lambda function: Obj(name=name, run=lambda: function(None))
    base.deregister_mod = _deregister
    base.get_ordered_mod_list = lambda: standins.CURRENT.game.other_mods
    sdk.logging = Obj(error=standins.ERRORS.append, warning=print, info=lambda text: standins.CURRENT.game.lines.append(text))
    base.MODS_DIR = standins.CURRENT.game.folder / "sdk_mods"
    base.ENGINE = Obj(GameViewport=Obj(World=Obj(GameState=standins.CURRENT.game.state)))
    standins.Option.save = Options.save
    return modules


standins._modules = _modules


class SavedMod(standins.Mod):
    """Mod with what the SDK adds: a name, a version, whether it is on, and a settings file that may not exist yet."""

    def __init__(self, **named: Any) -> None:
        super().__init__(**named)
        self.name, self.version, self.is_enabled = "Weather & Time Ultra", "test", False
        self.settings_file: Path | None = standins.CURRENT.game.settings_path

    def enable(self) -> None:
        self.by_itself = self.by_itself or not hasattr(standins.CURRENT.game, "mod")      # nobody has switched it on yet
        if not self.is_enabled:
            self.is_enabled = True
            super().enable()

    by_itself = False

    def disable(self, hooks_first: bool = True) -> None:
        self.is_enabled = False
        super().disable(hooks_first)

    def save_settings(self) -> None:
        """As the SDK does it (mods_base/settings.py): the file is emptied first and filled afterwards."""
        if self.settings_file is None:
            return
        with self.settings_file.open("w", encoding="utf-8") as file:
            if standins.CURRENT.game.dies_while_saving:
                raise SystemExit("the game is gone")
            SAVED.clear()
            SAVED.update(json.loads(json.dumps({option.identifier: option.value for option in every_option(Obj(mod=self))})))
            json.dump({"options": as_the_sdk_saves(self.options), "keybinds": {bind.identifier: bind.key for bind in self.keybinds}, "enabled": self.is_enabled},
                      file, indent=4)

    def load_settings(self) -> None:
        """As the SDK does it (mods_base/settings.py, options.py), with all it lets through. It names no encoding: on most PCs that is cp1252."""
        if self.settings_file is None:
            return
        try:
            with self.settings_file.open(encoding="cp1252") as file:
                saved = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            return
        if "options" in saved:
            as_the_sdk_loads(self.options, saved["options"])
        for bind in self.keybinds if "keybinds" in saved else ():
            if bind.identifier in saved["keybinds"]:
                key = saved["keybinds"][bind.identifier]
                bind.key = None if key is None else str(key)
        if saved.get("enabled", False):
            self.enable()


def as_the_sdk_saves(options: Any) -> dict[str, Any]:
    return {option.identifier: as_the_sdk_saves(option.children) if hasattr(option, "children") else option.value
            for option in options if type(option).__name__ != "ButtonOption"}


def as_the_sdk_loads(options: Any, saved: Any) -> None:
    for option in options:
        if option.identifier not in saved or type(option).__name__ == "ButtonOption":
            continue
        value = saved[option.identifier]
        if hasattr(option, "children"):
            if isinstance(value, dict):
                as_the_sdk_loads(option.children, value)
        elif hasattr(option, "min_value"):
            try:
                option.value = round(float(value)) if option.is_integer else float(value)
            except ValueError:
                pass
        elif hasattr(option, "choices"):
            option.value = str(value) if str(value) in option.choices else option.value
        elif type(option).__name__ == "BoolOption":
            option.value = bool(value) and not (isinstance(value, str) and value.strip().lower() == "false")
        else:
            option.value = value


standins.Mod = SavedMod
standins.Widget.IsChecked = lambda self: self.__dict__.get("checked", False)
standins.Widget.SetIsChecked = lambda self, on: setattr(self, "checked", on)
standins.Widget.GetValue = lambda self: self.__dict__.get("value", 0.0)
standins.Widget.SetValue = lambda self, value: setattr(self, "value", value)
standins.Widget.MapKey = lambda *_args: None
standins.Widget.SetPosition = lambda self, place: setattr(self, "place", place)
standins.Widget.SetSize = lambda self, size: setattr(self, "size", size)


class Session(standins.Game):
    """The host's game with the mod. ``run`` lets seconds pass for everybody."""

    def __init__(self, tmp: Path, file: bool = True, guests: int = 0, guest_file: bool = False, sky: str = "ToD_World_P",
                 saved: dict[str, Any] | None = None, time: float = 0.3, language: str = "en", has_settings: bool = True,
                 settings: str | None = "{}") -> None:
        self.folder, self.language = tmp, language
        self.settings_path = tmp / "sdk_mods" / "settings" / "weather_time_ultra.json"
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        if not has_settings:
            self.settings_path.unlink(missing_ok=True)
        elif settings is not None:                # None: the file that lies there
            self.settings_path.write_text(settings, encoding="utf-8")
        self.listed = True                        # in the SDK's list of mods
        self.lines: list[str] = []                # what the mod wrote to the log
        self.other_mods: list[Any] = []
        self.contexts: list[str] = []
        self.swapped: dict[str, str] = {}         # zone -> base sky that the game itself has put over it
        self.dies_while_saving = False
        paks = tmp / "OakGame" / "Content" / "Paks"
        paks.mkdir(parents=True, exist_ok=True)
        pak = paks / "WeatherTimeUltra_999_P.pak"
        pak.write_bytes(RIGHT_FILE) if file else pak.unlink(missing_ok=True)
        layers = vanilla_layers(sky.casefold())
        self.sky = Sky(layers | (new_layers() if file else set()), True, time, sky)
        self.sky.guests = [Sky(layers | (new_layers() if guest_file else set()), False, time, sky) for _ in range(guests)]
        self.state = Obj(PlayerArray=[Player() for _ in range(guests + 1)])
        bases = (GRASS, SNOW, BURN) if sky == "ToD_World_P" else ("Own_Cycle",)
        self.zones = [Zone("WorldTimeOfDayActor", self.sky, bases[0])]
        self.zones += [Zone("TimeOfDayVolume", self.sky, base, (i * 1000.0, 400.0)) for i, base in enumerate(bases)] if len(bases) > 1 else []
        self._saved = saved
        self.pages: list[str] = []                # what was opened in the browser
        self.asked = 0                            # so often GitHub was asked
        self.watch: surface.Watch | None = None   # somebody looks at the ground, with every picture
        self.laid = 0                             # so often the mod has changed one of its values
        self.kinds = surface.blend({})            # what the sky says about the kinds of weather where the player stands
        self._over: tuple[str, Any, float, float] = "", self.kinds, 0.0, 0.0
        self.base_fade = 5.0
        self.github: Any = releases("v0.0.1-alpha")
        super().__init__(MOD)
        self._no_network()

    def _no_network(self) -> None:
        """No test asks the real GitHub or opens the real browser, whatever it clicks. The thread does its work at once."""
        def fetch() -> bytes:
            self.asked += 1
            if isinstance(self.github, Exception):
                raise self.github
            return self.github

        class AtOnce:
            def __init__(self, target: Any, args: tuple[Any, ...], **_named: Any) -> None:
                self.start = lambda: target(*args)

        updates = self.part("updates")
        self.real_updates = {name: getattr(updates, name) for name in ("fetch", "threading", "os")}
        updates.fetch, updates.threading, updates.os = fetch, Obj(Thread=AtOnce), Obj(startfile=self.pages.append)

    def travel(self, authority: bool = True) -> None:
        super().travel(authority)
        self.stand(0.0)
        self.pc.IsInputKeyDown = lambda key: key.KeyName in self.held and not Focus.keeps(key.KeyName)
        self.held: set[str] = set()
        Focus.widget = None

    def stand(self, x: float) -> None:
        self.pc.Pawn.K2_GetActorLocation = lambda: Obj(X=x, Y=0.0, Z=0.0)

    def _own_clock(self) -> None:
        super()._own_clock()
        if self._saved is not None:
            for option in every_option(self.package):
                if option.identifier in self._saved:
                    option.value = self._saved[option.identifier]

    @property
    def guests(self) -> list[Sky]:
        return self.sky.guests

    @property
    def director(self) -> Any:
        return self.package.director

    @property
    def settings(self) -> Any:
        return self.part("settings")

    def join(self, file: bool = False) -> Sky:
        guest = Sky(vanilla_layers(self.sky.sky.casefold()) | (new_layers() if file else set()), False, 0.0, self.sky.sky)
        guest.receive(self.sky.everything())
        self.sky.guests.append(guest)
        self.state.PlayerArray.append(Player())
        return guest

    def run(self, seconds: float, frame: float = 0.05) -> None:
        """Unreal's order (UWorld::Tick): the actors, then the cameras with the mod's turn, then the network sends what stands there now."""
        self.sky.over = lambda: {zone.base for zone in self.zones if isinstance(zone, Zone)}
        for _ in range(round(seconds / frame)):
            self._now += frame
            for sky in (self.sky, *self.guests):
                sky.tick(frame)
            for modifier in range(2):
                standins.call(standins.TICK, standins.Thing("CameraModifier"))
            self._look_down(frame)
            if self.watch is not None:
                self.watch.look()
            self.sky.send()

    def _look_down(self, frame: float) -> None:
        """From one base sky to another, by a walk or because one is put over the region, the game goes in real seconds, whatever the clock does."""
        base, (over, was, left, whole) = self.under_foot[0], self._over
        new = surface.blend(self.sky._mix(base))
        if base != over:
            was, left = self.kinds, self.base_fade if over else 0.0
            whole = left
        left = max(0.0, left - frame)
        part = left / whole if whole else 0.0
        self._over = base, was, left, whole
        goes = lambda old, there: old * part + there * (1 - part)  # noqa: E731
        self.kinds = tuple(map(goes, was[0], new[0])), *map(goes, was[1:], new[1:])

    def lay(self, name: str, value: Any) -> None:
        self.laid += 1
        self.sky.materials[name] = value

    @property
    def under_foot(self) -> tuple[str, str]:
        """The base sky over the region where the player stands, and the one that belongs there: the map is painted for that."""
        body = self.pc.Pawn
        x = body.K2_GetActorLocation().X if body is not None and hasattr(body, "K2_GetActorLocation") else 0.0
        there = [zone for zone in self.zones if isinstance(zone, Zone)]
        zone = next((zone for zone in there[1:] if abs(x - zone.box[0]) <= zone.box[1]), there[0])
        return zone.base, zone.StartLayer

    paused = False

    def pause(self, seconds: float, frame: float = 0.05, turns: bool = True) -> None:
        """The game is paused, in every one of its menus as long as one is alone: the world stands, the picture is still drawn. The mod
        gets its turns all the same (bl4-fix has measured it with the same hook); ``turns``: whether it does."""
        self.paused = True
        for _ in range(round(seconds / frame)):
            self._now += frame
            if turns:
                standins.call(standins.TICK, standins.Thing("CameraModifier"))
            self.sky.light.frame(self.sky.shown)
        self.paused = False

    def swap(self, base: str) -> None:
        """A script of the game puts another base sky over the map (TimeOfDayBlueprintLibrary.TransitionToLayer, 148601a78)."""
        number = str(self.zones[0]._number)
        self.sky.bases[number] = self.swapped[number] = base

    def hitch(self, seconds: float) -> None:
        """One single frame that takes so long, for example while the next part of the world is loaded."""
        self.run(seconds, seconds)

    # --- the game's photo mode [143ff111c, 148b7476e, 143ffe226]: a pawn of its own as long as it is on. Its slider moves the sky
    # alone, not the number in the actor, and at the end the time from the beginning comes back. In co-op the world goes on meanwhile.
    def photo_mode(self) -> None:
        self._photo = standins.Thing("KPhotoModePawn")
        self._photo_from = self.sky.now
        self.zones.append(self._photo)

    def photo_time(self, hour: float) -> None:
        self.sky.now = hour / 24.0
        self.sky.draw()

    def photo_ends(self) -> None:
        self.photo_time(self._photo_from * 24.0)
        self.zones.remove(self._photo)

    def photo_frames(self, seconds: float, frame: float = 0.05) -> None:
        """Alone one can stop the world in it."""
        self.pause(seconds, frame)

    def arrive(self) -> None:
        """Until every weather is there and the sun has come back to the clock."""
        world, keeper = self.director.world, self.director.keeper
        for _ in range(400):
            owes = any(slot.want is not None and not slot.want.layer for key, slot in keeper.slots.items() if key in keeper.here)
            look = self.part("catalog").LOOKS.get(self.director.ruling)      # a combination comes when the colours of the last weather have gone
            owes = owes or look is not None and look.base and world.sky == "tod_world_p" and world.base != look.base
            if not (world.soft or world._lead or self.director.ready and owes or any(blend.left > 0.0 for sky in (self.sky, *self.guests) for blend in sky.blends.values())):
                break
            self.run(1.0, 0.1)
        self.run(1.0)

    @property
    def steps_left(self) -> bool:
        """Something of what the keeper wants to ask for is still to come, in a region that is loaded."""
        keeper = self.director.keeper
        return any(slot.steps for key, slot in keeper.slots.items() if key in keeper.here)

    def do(self, wish: Any, seconds: float = 1.5) -> None:
        self.director.wishes.append(wish)
        self.run(seconds)

    # --- the window
    def word(self, key: str, *values: Any) -> str:
        """What the mod calls this, in the language it speaks now."""
        return self.director.t(key, *values)

    def click(self, label: str) -> None:
        """A button by its words or by their key ("tab.time")."""
        window = self.package.window
        if label in self.director.t:
            label = self.word(label)
        found = [b for b in window.buttons if (b.action or b.hold) and (b.label == label or b.label.startswith(label + ":"))]
        assert found, f"no button {label!r}: {sorted({b.label for b in window.buttons})}"
        self.point(found[0])
        if window.question is not None:           # whoever answers has read the question
            self.run(0.7)
        found[0].widget().checked = True          # pressed and let go between two looks
        Focus.clicked(found[0].widget(), window.overlay.root)
        self.run(0.25)

    def point(self, target: Any) -> Any:
        """The mouse goes to this button, and is nowhere else. Gives its widget."""
        for button in self.package.window.buttons:
            button.widget().hovered = button is target
        return target.widget()

    def tap(self, key: str, seconds: float = 0.1) -> None:
        self.held.add(key)
        self.run(seconds)
        self.held.discard(key)
        self.run(0.2)


class Focus:
    """Who gets the keyboard and the controller. Unreal keeps the arrow keys, the D-pad and Tab for moving between widgets as soon as
    a widget has the focus, and Enter and A for pressing it: they never arrive at the game then (forums "UMG blocks Dpad", UE-28825)."""
    widget: Any = None                            # None: the game
    MOVES = {"Up", "Down", "Left", "Right", "Tab", "Gamepad_DPad_Up", "Gamepad_DPad_Down", "Gamepad_DPad_Left", "Gamepad_DPad_Right"}
    PRESSES = {"Enter", "SpaceBar", "Gamepad_FaceButton_Bottom"}

    @classmethod
    def give(cls, widget: Any) -> None:
        if widget is not None and getattr(widget, "bIsFocusable", False):
            cls.widget = widget

    @classmethod
    def clicked(cls, widget: Any, root: Any) -> None:
        """A click gives the focus to the first widget below the mouse that can have it."""
        if getattr(widget, "IsFocusable", True):
            cls.widget = widget
        else:
            cls.widget = root if getattr(root, "bIsFocusable", False) else None

    @classmethod
    def keeps(cls, key: str) -> bool:
        if cls.widget is None:
            return False
        return key in cls.MOVES or key in cls.PRESSES and str(cls.widget.Class.Name) in ("CheckBox", "Button")


def _back_to_the_game(*_args: Any) -> None:
    Focus.widget = None


standins.Library.SetInputMode_GameAndUIEx = lambda self, pc, widget, *_: Focus.give(widget)
standins.Library.SetFocusToGameViewport = _back_to_the_game
standins.Widget.SetBrushColor = lambda self, tint: setattr(self, "tint", tint)
standins.Widget.SetColorAndOpacity = lambda self, tint: setattr(self, "tint", tint.SpecifiedColor)
standins.Widget.SetFont = lambda self, font: vars(self).update(size_of_font=font.Size, face=getattr(font, "TypefaceFontName", ""))


def drawn(game: Session) -> list[Any]:
    """The widgets on the screen, bottom first, with place, size, tint and text. ``z``: 0 to 99 the frame, then the page, then a question."""
    def inside(panel: Any, level: int = 0) -> list[Any]:
        shown = sorted((c for c in panel.children if c.shown != 1), key=lambda c: getattr(c.Slot, "z", 0))       # 1: collapsed
        return [w for child in shown for w in (inside(child, 100 * child.Slot.z) if str(child.Class.Name) == "CanvasPanel" else [(level, child)])]

    found = [child for widget in game.widgets if widget.in_view for child in inside(widget.WidgetTree.RootWidget)]
    return [Obj(face=getattr(w, "face", ""), level=level, cls=str(w.Class.Name), x=w.Slot.place.X, y=w.Slot.place.Y, w=w.Slot.size.X, h=w.Slot.size.Y, z=level + getattr(w.Slot, "z", 0),
                tint=getattr(w, "tint", None), text=w.Text, font=getattr(w, "size_of_font", 0)) for level, w in found]


standins.Widget.SetZOrder = lambda self, z: setattr(self, "z", z)
