"""Everything the mod asks of the game. The only file that touches game objects; a name that changes in a patch is corrected here.

Facts behind it (build 26007962, read in the game's code; docs/how-it-works.md has the details):
- One WorldTimeOfDayActor per map owns clock and weather. Each player's game counts the time by itself and only follows the host when
  the host's actor sends something. ``TimeOfDay`` is compared and sent with every update of the actor; ``bTimeOfDayPaused`` and the
  weather lists are push-model properties: writing them from outside is never sent, only the game's own functions mark them as changed.
- A change of weather is a curve over the TIME OF DAY: old value now, new value at now + seconds / length of the day. Beside it a timer
  counts real seconds and ends it. So only a clock that goes forward at normal speed shows it softly; one that stands or crawls makes it
  snap at the end, a jump ends it at once. While a weather is on its way every clock therefore goes forward: "softly" below.
- The sky is only drawn anew when the clock moves or a new time arrives. So that of a standing clock is drawn five times a second.
- The "cinematic" time of the same actor is not replicated at all and stops the host's clock without a word to the guests.
- The light that the sky throws on the world is a picture of its own. The game renews it after 15 minutes of its day (70 seconds), in a
  round of 17 frames, with the sky as it was at the end of the round before; what is asked for meanwhile is forgotten. Nobody notices
  while the day goes its way. After a jump from noon to midnight the world stays as bright as at noon, for minutes, and for ever when
  the clock stands. So whoever changes the sky has to ask for light again and again until two rounds are over: "the light" below.
- The photo mode has a slider for the time of day. It moves the sky alone, not the actor's number, and puts the time from its beginning
  back at the end. In co-op the world goes on meanwhile. A mod that draws the time it holds would take the photographer's light away.
- Alone, the game is paused in each of its menus. Clock, weather and the list of weathers stand then, but the mod still gets its turns.
- Some missions and boss fights set the clock, and one fight puts another base sky over its map (``WorldBaseLayerOverrides``, one entry
  per zone). The weather then belongs to the forecast of that sky: _swapped. Such a jump counts like one of ours: _leapt.
"""

from __future__ import annotations

import ctypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import unrealsdk
from mods_base import ENGINE, MODS_DIR, get_pc
from unrealsdk.unreal import WeakPointer

from . import catalog, weather_file
from .cover import UNTOUCHED, Ground
from .daytime import DAY_SECONDS, SAME, STEP_BACK, Do, Order, distance
from .helpers import attempt
from .keeper import Region

HOLD_FOR = 1.0e6                                  # seconds: "until something else is asked"
PUSHES = (0.0, 0.15, 0.6, 2.0)                    # the actor copies the clock into its property a frame later: send again
HAIR, DRAW_EVERY = 1.2e-7, 2                      # see World._keep; at every second step of the clock
SETTLES = 3.0                                     # seconds after the last change until the light is surely right: twice 17 frames at 12 fps
GAME_FADE = 45.0                                  # so long the game's own weathers take at most to arrive (nearly all: 30 or 45 seconds)
LONGEST_TURN = SETTLES / 36                       # light needs frames, not seconds: so much of a pause or of a long frame counts, not more
LIGHT_EVERY, LIGHT_CALMLY, LIGHT_SELDOM = 0.1, 0.5, 3.0      # seconds between two requests: after a change / while a weather of ours is on its
#                                                   way / while one may be that the game has drawn after a jump
LIGHT_STAGES = 25                                 # so many times at most until a slow weather is there: each round costs the graphics card
LIGHT_STEP = 1.5 / 1440.0                         # so far a moving clock may go until the host's world gets new light
LIGHT_LATE, LIGHT_LATEST = 5.0, 40.0              # and now and then for a while longer: a weather can take longer than we have counted
LIGHT_RULE = 15.0 / 1440.0                        # so far the game itself lets it go (SkyLightEnvMapUpdateFrequency)
REPEATS = 1.0                                     # so long friends without the weather file are behind with their weather
LEAN = 30.0                                       # so many seconds a weather may take at most when the clock leans forward for it: 1.6 degrees of sun
HASTE = 6.0                                       # so many times faster than usual the sky makes up for a rest
NEW_HERE = 90.0                                   # so long a friend who has come may still see the light of another time
SINK = 1.0e-6                                     # see World._keep: 0.0004 degrees of sun
LEAP, LEAPS_EVERY = 20.0 / DAY_SECONDS, 5.0       # see World._leapt: so far a clock never goes between two looks; seconds between two leaps
VEIL_MOST = 0.16                                  # never stronger than this: friends still have to see their enemies
LOOK_AGAIN = 30                                   # seconds until a zone is asked once more what it is and where it lies: at least, and at most twice as many
MOST = 64                                         # never more entries of a list that comes over the network: on a friend's PC the host decides what is in it
FILE_PATTERN = "WeatherTimeUltra*.pak"
MATERIALS = "/Game/Common/Material/World/ParamCollections/MPC_World.MPC_World"
# field of cover.Ground -> name of the game (the third is spelled like that there). Nothing else in the game writes these
GROUND = {"snow": "Snow Masking Controls", "sand": "Sand Masking Controls", "shelter": "OcclusionOffset", "roofs": "Weather Oclcusion Type Controls"}
_libraries: dict[str, WeakPointer] = {}


def _library(name: str) -> Any:
    """Functions of the game that belong to nobody. Their object stays as long as the game runs, so it is looked for once."""
    if (known := _libraries.get(name)) is None or (library := known()) is None:
        library = unrealsdk.find_class(name).ClassDefaultObject
        _libraries[name] = WeakPointer(library)
    return library


def _name(value: Any) -> str:
    text = str(value)
    return "" if text == "None" else text


def _near(one: tuple[float, ...] | float, other: tuple[float, ...] | float) -> bool:
    """One of the four values of the ground."""
    pairs = zip(one, other, strict=True) if isinstance(one, tuple) else ((one, other),)
    return all(abs(a - b) < 0.01 for a, b in pairs)


def set_flag(holder: Any, name: str, value: bool) -> None:
    """Writes a bool as the byte 0 or 1. The SDK writes 0xFF for true, and the game's weather code compares with exactly 1."""
    prop = (getattr(holder, "_type", None) or holder.Class)._find_prop(name)
    if getattr(prop, "FieldMask", 0) != 0xFF:     # a bit field: the SDK does it right
        setattr(holder, name, value)
        return
    ctypes.c_uint8.from_address(holder._get_address() + prop.Offset_Internal).value = 1 if value else 0


def weather_files() -> list[Path]:
    try:
        return sorted((Path(MODS_DIR).parent / "OakGame" / "Content" / "Paks").rglob(FILE_PATTERN))
    except OSError:
        return []


def in_the_game(file: Path) -> str:
    """Its place inside the game folder. People post this in public, and the way to that folder may hold their name."""
    folder = Path(MODS_DIR).parent
    return file.relative_to(folder).as_posix() if file.is_relative_to(folder) else file.name


def file_installed() -> bool:
    """Whether the optional weather file lies in the game folder. (A file copied while the game runs counts after a restart; until then
    the keeper notices that the layer never shows and falls back.)"""
    return bool(weather_files())


def file_of_another_version() -> bool:
    """Whether a weather file lies there that does not belong to this version of the mod, alone or beside the right one."""
    def mark(file: Path) -> str:
        with file.open("rb") as opened:
            return opened.read(weather_file.AT.stop)[weather_file.AT].hex()
    try:
        return any(mark(file) != weather_file.MARK for file in weather_files())
    except OSError:
        return False


@dataclass
class _Zone:
    """What a zone is and where it lies. That stays the same as long as it is loaded, and asking all of them every second was half of the longest
    turn of the mod."""
    at: WeakPointer
    until: float                                  # then it is looked at anew
    sky: str
    own: str                                      # its own base sky, as it says itself: may be empty
    name: str
    priority: int = 0
    box: tuple[tuple[float, float], ...] | None = None                       # (centre, half) along X, Y and Z; None: not asked yet


class World:
    """The sky of the current map, as the host sees it. Ask ``refresh`` first; it is False where there is nothing to control."""

    def __init__(self) -> None:
        self._pc = WeakPointer()
        self._actor = WeakPointer()
        self.new_map = False
        self._fresh = False                       # the same, until a look has come to its end without an error
        self.found = False                        # the last look has found a world with a sky, and a body in it
        self.host = False
        self.guests = 0
        self.players: frozenset[int] = frozenset()                           # who is there, only while there are guests: addresses, nothing about anybody
        self.sky = ""
        self.base = ""                            # base sky of a combination, empty = the game's own
        self._zones: dict[tuple[str, str], WeakPointer] = {}                 # the world drops zones while you travel
        self._known: dict[int, _Zone] = {}        # address -> what is known about it, for all that were there at the last look
        self._based: dict[int, WeakPointer] | None = None                    # zones that got their base sky from us; None: none ever on this map
        self.lent: dict[str, str] = {}            # name of a zone -> its own base sky, as long as another one lies over it
        self._paused_by_us = False
        self.moved = False                        # whether the clock ever went another way than the game's own
        self._pushes: list[float] = []
        self._stand: float | None = None          # where the clock stands
        self._sunk = 0.0                          # how far below that the time is that was sent last
        self._steps, self._forth = 0, False
        self._now, self._turned_at = 0.0, 0.0     # seconds of turns, without the pauses between them; and when the last turn was
        self._change = 0.0                        # seconds that the change needs which was just begun
        self._light_until = self._light_at = 0.0
        self._late_until = 0.0                    # so long it is asked for now and then after a weather
        self._drawn_until = 0.0                   # until then a weather may be on its way that the game has drawn after a jump
        self._lit: float | None = None            # the time of day whose light was asked for last
        self._lit_when = 0.0
        self._rest_until = 0.0                    # with guests the clock stands for a moment after it was set, see _keep
        self._hand_until = 0.0                    # the same for a clock that the mod moves: only after a jump or a hand on the sun
        self._run_past = False                    # it was moved fast: one step too far and back, see _keep
        self._came = self._settled = self._stopped = -NEW_HERE               # the last friend: when he came, when his sky was there; and
        #                                           when the clock was last taken from the game
        self._strolls = False                     # it is being moved slowly: the light follows in steps
        self._goes = True                         # it was going until now: by itself, or moved by us
        self._crawls = False                      # so slowly that a friend's game does not ask for new light for a long time
        self.leans = False                        # the clock does not go forward by itself, or too slowly: set by who asks for a weather
        self._went = 0.0                          # seconds the world went on: what the game's own timers count
        self.soft = False                         # a weather is on its way, and only a clock that goes forward shows that
        self._runs_until = self._waits = 0.0      # until then the game's timer for one weather runs; seconds of the one that waits for that
        self._broken = False                      # the clock was moved elsewhere meanwhile: then the weather is there at once
        self.spot = ("", "")                      # the region where the host stands
        self.home = ""                            # the base sky it has of its own, while a combination lies over it
        self._asked_at = self._begun_at = -1.0    # what is asked for in the same turn begins together
        self._lead = self._lead_end = 0.0         # so far the sky is ahead of the clock now; the time of day at which the weather is there
        self._led_at = self._owed = 0.0
        self._late = False                        # the clock has rested while a weather was on its way
        self._by_hand = False                     # the last step was made by the player's hand
        self._last: dict[tuple[str, str], str] = {}                          # region -> layer it showed last
        self._ours: dict[tuple[str, str], str] = {}                          # region -> layer we asked for last,
        self._running: dict[tuple[str, str], str] = {}                       # and the one that began last
        self._base_until = self._perhaps_until = 0.0                         # until then a base sky is on its way; the end of a weather that perhaps began meanwhile
        self._given: set[tuple[str, str]] = set()                            # given back: the weather that comes next is counted already
        self._scene = False                       # a cutscene or the photo mode has the light
        self._left = 0.0                          # so long the sky was still changing when that began
        self.paused = False                       # the world stands, the mod gets its turns all the same
        self.photo = False                        # the host takes a photo
        self._photo_at = 0.0                      # the time his picture shows
        self._swapped: dict[str, str] = {}        # zone -> base sky that the game itself has put over it
        self._seen = 0.0                          # the actor's time at the last look
        self._put: tuple[float, float] | None = None                         # where the clock was last, and when; None: nobody knows
        self._leapt_at = -LEAPS_EVERY
        self._gap: float | None = None            # so many seconds nobody has looked at the clock: it may have stood, or gone on
        self.leapt_to: float | None = None        # the game has set the clock itself, to this time, and it was noticed in the last step
        self._back_to, self._back_at = 0.0, -LEAPS_EVERY                     # where the clock was last taken back to, and when
        self.watches = False                      # a guest with a body: this PC sees to its own ground
        self._materials = WeakPointer()
        self.ground: Ground | None = None         # what was written last; None: not looked at yet on this map
        self._laid = UNTOUCHED                    # the same, also when another map has come since
        self.ground_free = True                   # False: somebody else writes there, or the game has other values now. Then it stays as it is

    # --- finding things ------------------------------------------------------------------------------------------------------------
    @property
    def player(self) -> Any | None:
        """The controller of this PC as it was found at the last look, at most a second ago. None when that found nothing: then somebody else has to ask."""
        return self._pc() if self.found else None

    @staticmethod
    def _actors(pc: Any, cls: str) -> list[Any]:
        found = _library("GameplayStatics").GetAllActorsOfClass(pc, unrealsdk.find_class(cls), [])
        actors = found[-1] if isinstance(found, tuple) else found
        return [actors[i] for i in range(len(actors))]

    def refresh(self) -> bool:
        """Looks at the map anew (under a tenth of a millisecond). False on the title screen, while loading, and for guests."""
        self.new_map = self.watches = self.found = False
        self._zones = {}
        pc = get_pc(possibly_loading=True)
        if pc is None or pc.Pawn is None:
            return False
        actors = self._actors(pc, "WorldTimeOfDayActor")
        if not actors:
            return False
        actor = actors[0]
        self.host = bool(actor.HasAuthority())
        self.sky = self._sky_of(actor)
        if self.sky.startswith("tod_cycle_mainmenu"):
            return False
        before = self._actor()                    # None when that map is gone: the new actor may lie at the same address
        self._pc, self._actor, self.found = WeakPointer(pc), WeakPointer(actor), True
        self.photo = bool(attempt("photo mode", self._actors, pc, "KPhotoModePawn", otherwise=()))       # lives as long as the mode is on
        if before is None or before._get_address() != actor._get_address():
            self._fresh, self.base, self._paused_by_us, self._scene, self._known = True, "", False, False, {}
            self._pushes, self._based, self.lent = [], None, {}
            self._stand, self._lit, self._goes = None, None, True
            self.soft, self._runs_until, self._waits, self._lead = False, self._went, 0.0, 0.0
            self._base_until = self._perhaps_until = 0.0
            self._last, self._ours, self._running, self._given, self._put = {}, {}, {}, set(), None
            self._back_at = -LEAPS_EVERY
            self.ground, self.ground_free, self.paused = None, True, False
        if not self.host:
            self._look_over(pc, actor)
            self.watches = True
            return False
        state = ENGINE.GameViewport.World.GameState
        self.guests = max(0, len(state.PlayerArray) - 1) if state is not None else 0
        there = state.PlayerArray if self.guests else ()
        self.players = frozenset(player._get_address() for i in range(min(len(there), 16)) if (player := there[i]) is not None)
        self.refresh_zones()
        self.new_map, self._fresh = self._fresh, False
        return True

    @staticmethod
    def _sky_of(zone: Any) -> str:
        if sky := _name(getattr(zone.TimeOfDayCycleDef, "_name", "None")).casefold():
            return sky
        return catalog.WORLD if _name(zone.StartLayer).casefold() in catalog.WORLD_BASES else ""

    def _look_at(self, zone: Any, now: float) -> _Zone:
        """What this zone is: from memory, if it is still the same one. (A new one may lie where a dropped one was.)"""
        if (known := self._known.get(address := zone._get_address())) is None or known.at() is None or now >= known.until:
            until = now + LOOK_AGAIN + len(self._known) % LOOK_AGAIN         # those that came together are not all asked again in the same turn
            known = self._known[address] = _Zone(WeakPointer(zone), until, self._sky_of(zone), _name(zone.StartLayer), str(zone.Name).casefold())
        return known

    def _base_of(self, zone: _Zone, is_actor: bool = False) -> str:
        if self.base and zone.sky == catalog.WORLD:
            return self.base
        return self._swapped.get("worldtimeofdayactor" if is_actor else zone.name) or zone.own or catalog.DEFAULT_BASE.get(zone.sky, "")

    @staticmethod
    def _contains(zone: _Zone, spot: tuple[float, ...]) -> bool:
        if zone.box is None:
            if (volume := zone.at()) is None:
                return False
            centre, half = volume.GetActorBounds(False, unrealsdk.make_struct("Vector"), unrealsdk.make_struct("Vector"), False)[-2:]
            zone.box, zone.priority = tuple((float(getattr(centre, axis)), float(getattr(half, axis))) for axis in "XYZ"), int(volume.Priority)
            if not all(size > 0.0 for _middle, size in zone.box):
                zone.until = 0.0                  # it is only just coming: the next look asks again
        return all(abs(at - middle) <= size for at, (middle, size) in zip(spot, zone.box, strict=True))

    def _look_for_swaps(self, actor: Any) -> None:
        """Only outside of the open world: there nobody but the mod does that, and it knows what it has done."""
        self._swapped = {}
        if self.sky != catalog.WORLD:
            entries = actor.WorldBaseLayerOverrides
            for i in range(min(len(entries), MOST)):
                self._swapped[str(entries[i].ZoneId).casefold()] = _name(entries[i].BaseLayerOverride)

    def here(self) -> tuple[str, str]:
        """(sky, base) of the zone the host stands in, by the boxes of the zones; the map's own sky when he is in none. ``home`` is the base
        sky that belongs to this zone while a combination lies over it."""
        pc, actor = self._pc(), self._actor()
        if pc is None or actor is None or (body := pc.Pawn) is None:
            return self.sky, self.base
        address, there, best = actor._get_address(), body.K2_GetActorLocation(), None
        spot = float(there.X), float(there.Y), float(there.Z)
        for other, zone in self._known.items():
            if other != address and self._contains(zone, spot) and (best is None or zone.priority > best.priority):
                best = zone
        stands = best or self._look_at(actor, self._now)
        self.home = stands.own if self.base else ""
        return stands.sky if best else self.sky, self._base_of(stands, best is None)

    # --- weather -------------------------------------------------------------------------------------------------------------------
    def regions(self) -> list[Region]:
        actor = self._actor()
        if actor is None:
            return []
        shown = {}
        entries = actor.WorldWeatherData
        for i in range(min(len(entries), MOST)):
            entry = entries[i]
            shown[str(entry.ForecastCurveId).casefold()] = _name(entry.CurrentWeather), float(entry.TransitionTime) if self._paused_by_us else 0.0
        found = [Region(sky, base, *shown.get(f"{sky}_{base}_forecast".casefold(), ("", 0.0))) for sky, base in self._zones if sky in catalog.SKIES]
        for region in found:                      # the game has drawn one by itself: that has to arrive softly as well
            if self._last.get(region.key, region.shown) != region.shown and self._ours.get(region.key, "").casefold() != region.shown.casefold():
                counted = region.key in self._given
                self._given.discard(region.key)
                self._running.pop(region.key, None)                          # whatever we ask for next begins anew, also the one that was ours last
                if region.takes and (self.guests or region.key == self.spot):
                    self._comes(min(region.takes, GAME_FADE), drawn=True, beside=counted)
            self._last[region.key] = region.shown
        return found

    def _zone(self, region: Region) -> Any | None:
        pointer = self._zones.get(region.key)
        return pointer() if pointer is not None else None

    @staticmethod
    def _forecast(layer: str, fade: float, stay: float = 0.0) -> Any:
        """``stay``: ends by itself after so many seconds. 0: never."""
        forecast = unrealsdk.make_struct("TimeOfDayWeatherForecast", layer=layer, Chance=1.0, MinimumDuration=0.0 if stay else HOLD_FOR,
                                         TransitionTime=float(fade), MaxDuration=float(stay), TransitionOutTime=float(fade))
        set_flag(forecast, "bLimitDuration", stay > 0.0)
        return forecast

    def request(self, region: Region, layer: str, fade: float) -> bool:
        zone, actor = self._zone(region), self._actor()
        if zone is None or actor is None:
            return False
        if not bool(actor.bEnableWeather):        # a map without weather: only then the list goes to the guests
            set_flag(actor, "bEnableWeather", True)
        fade = self._fade(fade)
        zone.TransitionWeatherLayer(self._forecast(layer, fade))
        if self._went >= self._timer_until or self._begun_at == self._went:
            self._running[region.key] = layer
        elif self._waits and self._went >= self._runs_until:
            self._running = dict(self._ours)      # the one that has waited is on its way now
        if region.shown.casefold() != layer.casefold():                      # else it is there already
            # back to the one that is just arriving: what friends without the weather file needed in between never begins here. (Not the ones that begin
            # in this very turn: each region counts with its own time, and the clock waits for the slowest)
            back = self._begun_at != self._went < self._runs_until and self._running.get(region.key) == layer
            self._comes(REPEATS if back else fade)
        self._ours[region.key] = layer
        self._given.discard(region.key)
        self._sky_changes(fade)
        self.push()
        return True

    def give_back(self, region: Region, layer: str, fade: float, stay: float = 1.0, seen: bool = True) -> None:
        """Our weather ends in a second, or a little later; then the game's own forecast takes over. ``seen``: False when another base sky with
        another weather takes its place in the same moment: then the clock follows that one, not this."""
        zone = self._zone(region)
        if zone is not None:
            fade = self._fade(fade)
            zone.TransitionWeatherLayer(self._forecast(layer, fade, stay))
            self._given.add(region.key)
            if seen:
                self._comes(fade + stay)
            self._sky_changes(fade + stay)
            self.push()

    # --- what lies on the ground (cover.py) ---------------------------------------------------------------------------------------------
    def _collection(self) -> Any:
        """The numbers that all materials of the world share. The sky writes into the same ones, with the same function [1449cea6e, 14490d20c], and only
        what has changed. They belong to the running map: the next one begins with those of the game, and no file knows about it."""
        if (found := self._materials()) is None:
            found = unrealsdk.find_object("MaterialParameterCollection", MATERIALS)
            self._materials = WeakPointer(found)
        return found

    def _numbers(self, pc: Any, name: str) -> tuple[float, ...]:
        value = _library("KismetMaterialLibrary").GetVectorParameterValue(pc, self._collection(), name)
        return float(value.R), float(value.G), float(value.B), float(value.A)

    def types(self) -> tuple[float, ...] | None:
        """How much sand, rain, snow and ash the sky of this PC wants now, whoever has asked for it, and how hard it rains."""
        if (pc := self._pc()) is None or not self.ground_free:
            return None
        if self.ground is None:
            self._look_at_the_ground(pc)
            if not self.ground_free:
                return None
        pours = _library("KismetMaterialLibrary").GetScalarParameterValue(pc, self._collection(), "Rain_Intensity")
        return *self._numbers(pc, "Weather Types Global Offset"), float(pours)

    def _look_at_the_ground(self, pc: Any) -> None:
        """Once on each map: only a ground as the game ships it, or as we left it, is ours to change."""
        shelter = float(_library("KismetMaterialLibrary").GetScalarParameterValue(pc, self._collection(), GROUND["shelter"]))
        there = Ground(self._numbers(pc, GROUND["snow"]), self._numbers(pc, GROUND["sand"]), shelter, self._numbers(pc, GROUND["roofs"]))
        # one by one: the last thing we wrote may have gone to a map that had just begun, and there it lies beside the values of the game
        known = [next((known for known in (ours, last) if _near(found, known)), None) for found, ours, last in zip(there, UNTOUCHED, self._laid, strict=True)]
        self.ground_free = None not in known
        self.ground = Ground(*known) if self.ground_free else there

    def lay(self, ground: Ground) -> None:
        """Writes what has changed."""
        if (pc := self._pc()) is None or self.ground is None or not self.ground_free or ground == self.ground:
            return
        library, collection = _library("KismetMaterialLibrary"), self._collection()
        for field, name in GROUND.items():
            if (new := getattr(ground, field)) == getattr(self.ground, field):
                continue
            if isinstance(new, tuple):
                library.SetVectorParameterValue(pc, collection, name, unrealsdk.make_struct("LinearColor", R=new[0], G=new[1], B=new[2], A=new[3]))
            else:
                library.SetScalarParameterValue(pc, collection, name, new)
            self.ground = self._laid = self.ground._replace(**{field: new})                             # one by one: if the next one fails, this one is known

    def veil(self, colour: tuple[float, float, float], before: float, after: float, seconds: float, ends: bool = False) -> None:
        """A faint colour over the picture of every friend, from one strength to another: an ordinary function of the engine that the host may
        call on their controllers. ``ends``: nothing of it stays. The host's own picture has the real weather."""
        pc = self._pc()
        if pc is None or not self.host:
            return
        own, struct = pc._get_address(), unrealsdk.make_struct
        red, green, blue = (int(255 * min(max(part, 0.0), 1.0)) for part in colour)
        before, after = (min(max(part, 0.0), VEIL_MOST) for part in (before, after))
        for other in self._actors(pc, "PlayerController"):
            if other._get_address() != own:
                other.ClientSetCameraFade(not ends, struct("Color", R=red, G=green, B=blue, A=255), struct("Vector2D", X=before, Y=after), float(seconds), False, True)

    def set_base(self, base: str, fade: float) -> bool:
        """Puts one base sky over the whole open world, or gives every region its own back. True when something changed."""
        if base == self.base or self.sky != catalog.WORLD:
            return False
        if self._pc() is None or self._actor() is None:
            return False
        self.base, self._based = base, {}
        self.refresh_zones(fade)
        self.push()
        return True

    def still_there(self) -> bool:
        """For the moment in which the mod is switched off while the host has no body: sky and regions are there all the same."""
        if not self.host or self._pc() is None or self._actor() is None:
            return False
        self.refresh_zones()
        return True

    def _look_over(self, pc: Any, actor: Any) -> tuple[list[Any], list[_Zone]]:
        """The zones that are loaded now, and what is known about each. Changes nothing in the game."""
        self._look_for_swaps(actor)
        there = [actor, *self._actors(pc, "TimeOfDayVolume")]
        looks = [self._look_at(zone, self._now) for zone in there]
        self._known = {zone._get_address(): known for zone, known in zip(there, looks, strict=True)}                # what has been dropped is forgotten
        return there, looks

    def refresh_zones(self, fade: float = 5.0) -> None:
        """The zones that are loaded now. The world loads and drops them while you travel: a new one gets the base sky of the others."""
        pc, actor = self._pc(), self._actor()
        self._zones = {}
        if pc is None or actor is None:
            return
        there, looks = self._look_over(pc, actor)
        given = set()                             # names, and two zones may have the same one: so it is forgotten when all are told
        for zone, known in zip(there, looks, strict=True):
            sky = known.sky
            if self._based is not None and sky == catalog.WORLD and (self.base or known.name in self.lent) \
                    and ((based := self._based.get(zone._get_address())) is None or based() is None):           # else no sky of ours ever lay over it
                own = known.own or catalog.DEFAULT_BASE[sky]
                if not attempt("put another sky over a region", self._put_over, zone, self.base or own, self._fade(fade), otherwise=False):
                    continue                      # the game has refused: the next look tries it again. Until then no weather, it would go into the list of the other sky
                if self.base and self.base != own:
                    self.lent[known.name] = own
                else:
                    given.add(known.name)
            if sky in catalog.SKIES or zone is actor:
                self._zones.setdefault((sky, self._base_of(known, zone is actor)), WeakPointer(zone))
        self.lent = {name: own for name, own in self.lent.items() if name not in given}

    def _put_over(self, zone: Any, base: str, fade: float) -> bool:
        zone.TransitionBaseLayer(base, float(fade))
        assert self._based is not None
        self._based[zone._get_address()] = WeakPointer(zone)                 # a new zone may lie where a dropped one was
        self._comes(fade, base=True)
        self._sky_changes(fade)
        self.push()
        return True

    @property
    def holds_the_clock(self) -> bool:
        return self._paused_by_us

    @property
    def keeps_something(self) -> bool:
        """Something of ours is still in the running map."""
        return self._actor() is not None and (self._paused_by_us or bool(self.base or self.lent) or self.ground_free and self.ground is not None and self.ground != UNTOUCHED)

    def same_map(self) -> bool:
        return self._actor() is not None

    def in_a_menu(self) -> bool:
        return (pc := self._pc()) is not None and bool(pc.bShowMouseCursor)

    def give_back_late(self) -> bool:
        """After the mod has been switched off. The game notes the base sky of a zone under the zone's name, for as long as the map is open, and only
        the zone itself can change that. One that was not loaded at the end gets its own sky back as soon as it is there. True: nothing is left
        to do."""
        actor = self._actor()
        if actor is None or not self.lent:        # that map is gone, and its notes with it
            self.lent = {}
            return True
        if (pc := get_pc(possibly_loading=True)) is None:
            return False
        given = set()
        for zone in [actor, *self._actors(pc, "TimeOfDayVolume")]:
            if own := self.lent.get(name := str(zone.Name).casefold()):
                zone.TransitionBaseLayer(own, 2.0)
                actor.ForceNetUpdate()
                given.add(name)
        self.lent = {name: own for name, own in self.lent.items() if name not in given}                             # only now: after an error it is tried again
        return not self.lent

    # --- softly --------------------------------------------------------------------------------------------------------------------
    def _fade(self, seconds: float) -> float:
        """A clock that leans forward shall not go too far for it."""
        return min(seconds, LEAN) if self.leans else seconds

    @property
    def _timer_until(self) -> float:
        return self._runs_until + self._waits

    def arrives_in(self) -> float:
        return max(0.0, self._timer_until - self._went)

    def _comes(self, seconds: float, drawn: bool = False, beside: bool = False, base: bool = False) -> None:
        """A weather is on its way. The game plays one after another, and remembers only the last one that waits. ``drawn``: by the game
        itself, in one region: in the others something of ours may wait all the same. ``beside``: it is the one that follows ours, and that is
        on its way already. ``base``: another base sky, and nobody can say whether a weather has to wait for that or begins at once. The later end counts."""
        actor, now = self._actor(), self._went
        if actor is None:
            return
        if self._waits and now >= self._runs_until:
            self._runs_until, self._waits = self._runs_until + self._waits, 0.0                    # its turn has come
        if beside:
            self._runs_until = max(self._runs_until, now + seconds)
        elif drawn and now < self._runs_until and self._begun_at != now:
            self._waits = max(self._waits, seconds)
        elif now >= self._runs_until or self._begun_at == now:
            self._runs_until, self._begun_at = max(self._runs_until if self._begun_at == now else 0.0, now + seconds), now
            if base:
                self._base_until, self._perhaps_until = now + seconds, 0.0
        else:
            if now < self._base_until and self._asked_at != now:
                self._runs_until = max(self._runs_until, self._perhaps_until)
                self._perhaps_until = self._perhaps_until or now + seconds
            self._waits = max(seconds, self._waits if self._asked_at == now else 0.0)
        self._asked_at = now
        self._lead_end = (float(actor.TimeOfDay) + (self._timer_until - now) / self.day_length) % 1.0
        self.soft, self._broken = True, False
        self._sky_changes(self._timer_until - now)
        self._late_until = max(self._late_until, self._now + self._timer_until - now + SETTLES + LIGHT_LATEST)

    def _look_softly(self, actor: Any, by_hand: bool) -> None:
        """Whether the weather is still on its way. After a hand on the sun: only if the way can still be made. Pulled forward the weather is
        there at once, pulled far back it comes with a cut when the game's timer ends; nothing can be done about that."""
        left = self._timer_until - self._went
        if self._broken and not by_hand and self._by_hand and 0.0 < distance(float(actor.TimeOfDay), self._lead_end) * self.day_length < HASTE * left:
            self._broken, self._late = False, True
        self._by_hand = by_hand
        self.soft = left > 0.0 and not self._broken

    def _planned(self, actor: Any) -> float:
        """Where the sky has to be now so that the weather is there in time."""
        passed, self._led_at = min(self._went - self._led_at, 0.5), self._went
        sky, left = float(actor.TimeOfDay), max(self._timer_until - self._went - 0.2, passed, 1e-3)
        way = max(distance(sky, self._lead_end), 0.0)
        return sky + min(way * min(1.0, passed / left), HASTE * passed / self.day_length)

    def _lean(self, order: Order, actor: Any) -> Order:
        """While a weather is on its way the sky goes forward as it does in the game, whether the clock is slower, faster, stands or turns.
        Afterwards it comes back to the clock in small steps. Nobody sees it: the sun goes at its natural pace, 1.6 degrees in half a
        minute."""
        if self.soft:
            sky = self._planned(actor)
            self._lead = max(0.0, distance(order.at, sky))                   # a faster clock goes on from where the sky is
            return Order(Do.MOVE, sky % 1.0, on_the_way=order.on_the_way)
        passed, self._led_at = min(self._went - self._led_at, 0.5), self._went
        if not self._lead:
            return order
        self._owed += 2.0 * passed / self.day_length
        if self._owed < min(STEP_BACK, self._lead):
            return Order(Do.HOLD, float(actor.TimeOfDay), on_the_way=True)
        self._lead, self._owed = max(0.0, self._lead - self._owed), 0.0
        return Order(Do.MOVE, (order.at + self._lead) % 1.0, on_the_way=order.on_the_way)

    def _catch_up(self, order: Order, actor: Any) -> Order:
        """A clock that rested while a weather was on its way has to make up for that, or the last bit of the weather would come at once.
        Then it belongs to the game again."""
        way = distance(float(actor.TimeOfDay), self._lead_end) * self.day_length
        if not self.soft or way <= 1.02 * (self._timer_until - self._went):
            self._late, self._led_at = False, self._went
            return order
        return Order(Do.MOVE, self._planned(actor) % 1.0)

    # --- time ----------------------------------------------------------------------------------------------------------------------
    @property
    def time(self) -> float | None:
        """Where the clock is. The sky may be a little ahead of it, see _lean."""
        if (actor := self._actor()) is None:
            return None
        self._seen = float(actor.TimeOfDay)
        return (self._seen - self._lead) % 1.0

    @property
    def day_length(self) -> float:
        return catalog.DAY_SECONDS.get(self.sky, DAY_SECONDS)

    def follow(self, order: Order, looked: bool = False) -> bool:
        """Carries out one order for the clock. True when the clock jumped: the game has then drawn a new weather. ``looked``: ``in_a_scene`` was asked
        in this very turn, and said no."""
        pc, actor, self.leapt_to = self._pc(), self._actor(), None
        if pc is None or actor is None or not looked and bool(actor.bUseCinematicTimeOfDay):
            return False                          # in a cutscene the light belongs to the director of the scene
        before, lead = self._put[0] if self._put is not None else self._seen, self._lead
        if self._leapt():
            self.leapt_to = self._seen
        if self.leapt_to is not None and self._now - self._leapt_at >= LEAPS_EVERY and not order.by_hand and (
                order.do in (Do.RUN, Do.MOVE) or order.do is Do.HOLD and abs(distance(order.at, self.leapt_to - lead)) < SAME):
            self._leapt_at = self._now            # not when frozen time brings the clock back anyway
            order = Order(Do.JUMP, self.leapt_to, then_run=order.do is Do.RUN)
        if order.do is Do.JUMP or order.by_hand:
            if order.back and self._now - self._back_at < LEAPS_EVERY and abs(distance(self._back_to, order.at)) < 0.01:
                return False                      # somebody else holds the clock elsewhere: two times that take turns ten times a second hurt the eyes
            self._back_to, self._back_at = order.at, self._now if order.back else -LEAPS_EVERY
        self._look_softly(actor, order.by_hand)
        goes = order.do in (Do.RUN, Do.MOVE) or order.on_the_way
        later = self.soft and self._run_past      # one step too far now, and a friend's game would begin the weather there
        near = self._lit is not None and abs(distance(self._lit, order.at)) < LIGHT_STEP
        if self.guests and not later and (self._now < self._rest_until and (order.do is Do.RUN and self._paused_by_us or order.do is Do.HOLD and self.soft and near)
                                          or self._now < self._hand_until and order.do is Do.MOVE and not order.by_hand and near):
            order, goes = Order(Do.HOLD, float(actor.TimeOfDay) if self._stand is None else self._stand, on_the_way=True), True
            self._late = self.soft
        elif order.do in (Do.HOLD, Do.MOVE) and not order.by_hand:
            order = self._lean(order, actor)
        elif order.do is Do.RUN and self._late:
            order = self._catch_up(order, actor)
        else:
            self._lead = 0.0
            if order.do is not Do.RUN:            # a jump, or a hand on the sun
                self.soft, self._broken = False, True
        if order.do is Do.RUN and not self._paused_by_us:
            self._goes = True
            return False
        library = _library("TimeOfDayBlueprintLibrary")
        jumped = order.do is Do.JUMP
        self.moved = self.moved or order.at != self.leapt_to                 # where the game has put it itself it is still the game's own
        if not order.on_the_way:
            self._crawls = order.do is Do.MOVE and abs(distance(float(actor.TimeOfDay), order.at)) < LIGHT_STEP * LIGHT_EVERY
        if jumped or order.do is Do.MOVE:
            self._light_for(order.at, jumped, order.by_hand)
        elif self._strolls and not order.on_the_way:                         # the slow way is over: now the light has to be right
            self._strolls = False
            self._sky_changes(0.0)
        if jumped and order.at != self.leapt_to:  # the game's own way: also moves its events and forecasts. What it has done itself is not done
            library.SetTimeOfDay(pc, order.at)    # again: it would throw out a weather that the script has set together with the time
        if order.do is Do.RUN or (jumped and order.then_run and not self.guests):
            if self._paused_by_us:
                library.StartTimeOfDay(pc)
                self._paused_by_us = False
                self.push()
        else:
            if not bool(actor.bTimeOfDayPaused):
                library.PauseTimeOfDay(pc)
                self._paused_by_us, self._stopped = True, self._now
                self.push()
                if self._crawls or (jumped and self._settled > self._came > self._now - NEW_HERE and abs(distance(before, order.at)) < 1.1 * LIGHT_RULE):
                    self._light_anew()            # nobody else will bring it for a long time; a longer jump is a request by itself
            if order.do is Do.HOLD:
                if self._goes and not (order.told or order.on_the_way):
                    self._light_anew()            # a clock that goes has light that is up to half an hour old, one that stands would keep it
                self._keep(actor, order.at)
            elif not jumped:
                self._draw_at(actor, order.at)
        if order.do is not Do.HOLD:
            self._stand = None
        self._goes = goes
        if jumped:
            actor.TimeOfDay = order.at
            self._put = order.at, self._went
            self.push()
        return jumped

    def _leapt(self) -> bool:
        """Whether the clock stands somewhere else than it can have come to: the game has set it, as some missions and boss fights do. It has
        drawn a new weather then, and its light would come minutes late, as after every jump. So ``follow`` does what it does after one of
        ours, but not more often than every few seconds: another mod may set the clock all the time."""
        before, self._put = self._put, (self._seen, self._went)
        gap, self._gap = self._gap, None
        if before is None:                        # a new map, or the mod was off: nobody knows what has happened to the clock and its light
            self._sky_changes(0.0)
            self.push()
            return False
        went = (self._went - before[1]) / self.day_length
        if gap is None:
            leapt = abs(distance(before[0] + (0.0 if self._paused_by_us else went), self._seen)) > LEAP
        else:                                     # after a scene, a photo or without a body: anything between "stood" and "went on"
            most = max(went, gap / self.day_length) + LEAP
            leapt = most < 0.5 and not -LEAP <= distance(before[0], self._seen) <= most
        if leapt:
            self._lead, self._late = 0.0, False
            self.push()                           # the friends hear of it at once, whatever is done here
        return leapt

    def looked_away(self, seconds: float) -> None:
        """So long the mod got no turn for the clock: the host had no body."""
        self._gap = max(self._gap or 0.0, seconds)

    def _draw_at(self, actor: Any, at: float) -> None:
        """Draws the sky for this time, here and, with the next update, on every other machine. No new weather is drawn by lot."""
        actor.TimeOfDay = at
        self._put = at, self._went
        actor.OnRep_TimeOfDay()
        if self.guests:
            actor.ForceNetUpdate()

    def _keep(self, actor: Any, at: float) -> None:
        """The clock stands, the sky lives: clouds and the way from one region to the next go on. (A weather needs more: _lean.)

        Here the same time is simply drawn again. A guest's game only draws when the number it gets has changed, so with guests it goes
        a hair forth and back: two steps of a 32 bit number, 0.0008 seconds of the game's day. Unreal ignores a turn of the sun that
        small, so its light and the shadows in memory stay as they are.

        And a guest's game only asks for new light when the time it gets is 15 minutes later than at its last request, or earlier, if
        only by a hair. So while the light has to follow, the time sinks a little with each step, and does not climb back afterwards.
        After a fast move the last request may be 14 minutes old: then the guests are sent once beyond the 15 minutes and back."""
        if self._stand is None or abs(distance(self._stand, at)) > SAME + self._sunk:
            self._stand, self._sunk = at, 0.0     # never the moved time itself, or the clock would creep
        self._steps += 1
        if not self.guests:
            if self._steps % DRAW_EVERY == 0:
                self._draw_at(actor, self._stand)
            return
        if self._run_past and not self.soft:
            self._run_past = False
            self._draw_at(actor, self._stand)
            actor.TimeOfDay = self._stand + 1.1 * LIGHT_RULE * (1 if self._stand < 0.9 else -1)      # only sent: here nobody sees it
        elif self._now < self._rest_until:
            self._sunk, self._forth = self._sunk + SINK, False
            self._draw_at(actor, (self._stand - self._sunk) % 1.0)
        elif self._steps % DRAW_EVERY == 0:
            self._forth = not self._forth
            self._draw_at(actor, (self._stand - self._sunk + (HAIR if self._forth else 0.0)) % 1.0)

    # --- the light -----------------------------------------------------------------------------------------------------------------
    def _sky_changes(self, seconds: float) -> None:
        """The sky looks different from now on, or will within so many seconds."""
        self._change = max(self._change, seconds + SETTLES)

    def friend_comes(self) -> None:
        self._came = self._now

    def _light_anew(self) -> None:
        """Nobody knows when a friend's game asked last, and with which sky: once past its rule and back, then the clock rests."""
        self._sky_changes(0.0)
        self._run_past, self._rest_until = self.guests > 0, self._now + SETTLES
        self._hand_until = self._rest_until

    def settle(self) -> None:
        """A friend has arrived. His sky began at another time, and his world has the light of that: the clock rests until it is right."""
        self._settled, self._rest_until = self._now, self._now + SETTLES
        if self._came > self._now - NEW_HERE and (self._crawls or self._stand is not None and self._stopped >= self._came):
            self._light_anew()                    # the clock has gone on since he came: the time cannot just sink below his

    def look_for_pause(self) -> None:
        """In co-op the game never pauses."""
        self.paused = not self.guests and (pc := self._pc()) is not None and bool(_library("GameplayStatics").IsGamePaused(pc))

    @property
    def stands_still(self) -> bool:
        """A scene, a photo, a pause: nobody moves the clock now."""
        return self._scene or self.paused

    @property
    def scene(self) -> bool:
        """Whether one was running at the last look."""
        return self._scene

    def in_a_scene(self) -> bool:
        """Whether a cutscene or the photo mode has sky and clock. They have a light of their own, too, so the world needs new one
        afterwards, here and at the guests."""
        was, actor = self._scene, self._actor()
        self._scene = actor is not None and (self.photo or bool(actor.bUseCinematicTimeOfDay))
        if self._scene:
            self._gap = self._gap or 0.0          # the clock of a cutscene stands; that of a photo among friends goes on
        if self._scene and not was:
            self._left = max(0.0, self._light_until - self._now - SETTLES)
        if self._scene and self.photo:
            attempt("light for the photo", self._light_for_the_photo)
        if was and not self._scene:
            self._late = True                     # a weather may have been on its way
            self._sky_changes(self._left)
            self.settle()
            self._hand_until = self._rest_until   # also for a clock that is moved: friends may have got the time of the photo
            self.push()                           # the friends' clocks went on meanwhile, or show the time of the photo
        return self._scene

    def _light_for_the_photo(self) -> None:
        """The game asks for new light by the actor's number, and that stands while the photographer pulls the sun."""
        at = float(_library("TimeOfDayBlueprintLibrary").GetTimeOfDay(self._pc()))
        if abs(distance(self._photo_at, at)) > SAME:
            self._photo_at = at
            self._sky_changes(0.0)

    def _light_for(self, at: float, jumped: bool, by_hand: bool) -> None:
        """The clock goes to another time. A slow one gets one round of light every now and then, a jump until the light is right."""
        if self._lit is not None and not jumped and abs(distance(self._lit, at)) <= LIGHT_STEP:
            if by_hand and self._now < self._rest_until:                     # a hair further, but the friends' light was still on its way
                self._light_anew()
            return
        self._strolls = not (jumped or by_hand) and self._lit is not None and self._now - self._lit_when >= 1.0        # a hand can leap
        self._run_past = self.guests > 0 and not jumped and (by_hand or self._lit is not None) and not self._strolls
        if jumped or self._run_past:
            self._rest_until = self._now + SETTLES
        if jumped or by_hand:                     # not for a fast clock: it would stop for this again and again
            self._hand_until = self._now + SETTLES
        self._lit, self._lit_when = at, self._now
        if self._strolls:
            self._change = max(self._change, LIGHT_EVERY / 2)                 # one request
        else:                                     # a jump makes the game draw a new weather, and that takes its time
            self._sky_changes(0.0)
            if jumped:
                self._drawn_until = self._now + GAME_FADE + SETTLES

    def light(self, now: float) -> None:
        """Call every turn: asks the game for new light as long as the sky changes, and until two rounds after it. Whoever makes it
        night and pauses the game gets no turn for minutes: the light still has to come afterwards."""
        passed, self._turned_at = now - self._turned_at, now
        if self.paused and not self.photo:
            return                                # a weather does not go on meanwhile, so its light has to wait for it
        self._went += min(max(passed, 0.0), 0.4)  # the engine lets no frame count for more
        if self._run_past and self.soft:          # the light of the friends comes when the weather is there
            self._rest_until = self._hand_until = self._now + SETTLES
        self._now = now = self._now + min(max(passed, 0.0), LONGEST_TURN)
        if self._change:
            self._light_until, self._light_at, self._change = max(self._light_until, now + self._change), 0.0, 0.0
        until = max(self._light_until, self._drawn_until)
        if now >= max(until, self._late_until) or now < self._light_at or (actor := self._actor()) is None or bool(actor.bUseCinematicTimeOfDay):
            return
        if now >= until:
            wait = LIGHT_LATE
        elif now < self._light_until:
            left = self._light_until - now
            wait = LIGHT_EVERY if left <= SETTLES else max(LIGHT_CALMLY, left / LIGHT_STAGES)
        else:
            wait = LIGHT_EVERY if until - now <= SETTLES else LIGHT_SELDOM
        self._light_at = now + wait
        if (sky := actor.SkyLightComponent) is not None:
            sky.GbxTriggerSkyEnvMapUpdate()

    def draw_everywhere(self) -> None:
        """The clock jumps to where it stands: the game draws a new weather for every region, also for one that is not loaded now."""
        if (pc := self._pc()) is not None and (actor := self._actor()) is not None and not bool(actor.bUseCinematicTimeOfDay):
            _library("TimeOfDayBlueprintLibrary").SetTimeOfDay(pc, float(actor.TimeOfDay))
            self.push_now()

    def run_free(self) -> None:
        """The clock belongs to the game again."""
        pc = self._pc()
        if pc is not None and self._actor() is not None and self._paused_by_us:
            _library("TimeOfDayBlueprintLibrary").StartTimeOfDay(pc)
            self.push_now()
        self._paused_by_us, self._late, self._put = False, False, None
        self.soft, self._broken, self._lead, self._stand = False, True, 0.0, None                  # it goes on from where the sky is

    # --- telling the guests --------------------------------------------------------------------------------------------------------
    def push(self) -> None:
        self._pushes = list(PUSHES)
        self._pushed_at = 0.0

    def push_now(self) -> None:
        if (actor := self._actor()) is not None:
            actor.ForceNetUpdate()

    def push_due(self, now: float) -> None:
        """Call every turn: sends what changed, and again shortly after, because the actor takes over a new time one frame later."""
        if not self._pushes:
            return
        if self._pushed_at == 0.0:
            self._pushed_at = now
        sent = False
        while self._pushes and now - self._pushed_at >= self._pushes[0]:
            self._pushes.pop(0)
            sent = True
        if sent:
            self.push_now()

    _pushed_at = 0.0


def language() -> str:
    """The language the game runs in, in its own words: "en", "de", "es-419", "zh-Hans"."""
    try:
        return str(_library("KismetInternationalizationLibrary").GetCurrentLanguage())
    except Exception:  # noqa: BLE001 - only decides about the words
        return "en"
