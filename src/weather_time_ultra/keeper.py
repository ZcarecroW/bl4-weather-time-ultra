"""Keeps the wanted weather in every region, for every player.

Knows no game functions, only a ``Sky`` that can be asked. What it takes care of (all read in the game's code, docs/how-it-works.md):
- the game draws a new weather after each jump of the clock and on a new map: whatever is not ours any more is asked again;
- a player without the weather file ignores a name he does not know and keeps the weather before. So the new one is asked for, a moment
  later the closest vanilla one, and then the new one again. He moves to the vanilla one and stays there. Everybody else is on the way to
  the new one already, and the game remembers only the last weather that waits: nobody who has the file sees the vanilla one in between;
- most new weathers colour something that a vanilla weather does not state: the snow, the picture, the edges of the figures. Before one of those
  follows, a neutral one takes that back. It has to arrive first: the game plays one weather after another and remembers only the last one that
  waits, so whatever is asked for too early takes the place of the neutral one, and the colours stay;
- a layer the game does not show is given up after three tries instead of asking for ever, and so is the closest vanilla weather that stood in for
  it. Not for good: the file may be missing, but it may also have been a script of the game that held its own weather against ours, in a boss
  fight for example. So it is tried again on the next map, and after ten minutes.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass, field
from typing import Any, Protocol

from .catalog import LEAVES_TRACES, RESET_LAYER, Shown

HAND_OVER = 0.8                                   # seconds between the vanilla weather and the new one: enough for one update to every guest
BEGINS = 0.3                                      # and before that, until the new one has begun here
RESET_FADE, RESET_WAIT = 6.0, 7.0                 # the neutral weather: how quickly it comes at best, and until it has done its work
RESET_MOST = 20.0
PATIENCE = 60.0                                   # and so much longer it is waited for at most
CHECK_AFTER = 4.0
TRIES = 3
NEXT_TRY = 1.0                                    # seconds after a call that the game has refused
AGAIN = 600.0                                     # seconds until a weather that was given up is tried once more


@dataclass(frozen=True)
class Region:
    """One weather zone of the current map: the sky record, its base layer and the layer it shows now."""
    sky: str
    base: str
    shown: str
    takes: float = 0.0                            # seconds its last weather needs to arrive

    @property
    def key(self) -> tuple[str, str]:
        return self.sky, self.base


class Sky(Protocol):
    def request(self, region: Region, layer: str, fade: float) -> bool: ...
    def give_back(self, region: Region, layer: str, fade: float, stay: float = 1.0, seen: bool = True) -> None: ...
    def arrives_in(self) -> float: ...            # seconds until the last weather asked for is there, with the one before it that is still on its way


_NOTHING = Shown("")


def _washes(layer: str) -> bool:
    """Every weather of the file states all colours itself. So the neutral one takes back what others have left, and so does each one without colours of
    its own; but only when it has arrived."""
    return layer.startswith("WTU_") and layer not in LEAVES_TRACES


def _one_by_one(what: Callable[..., None], regions: Iterable[tuple[Any, ...]]) -> None:
    """One region that the game refuses is no reason to forget the others. The first error is reported afterwards."""
    refused: Exception | None = None
    for region in regions:
        try:
            what(*region)
        except Exception as error:  # noqa: BLE001 - it is raised below
            refused = refused or error
    if refused is not None:
        raise refused


def washing(fade: float) -> float:
    """Seconds in which the neutral weather arrives. Slower when everything goes slowly: many new weathers hold the sun near the horizon, and it
    travels back in this time."""
    return min(max(0.6 * fade, RESET_FADE), RESET_MOST)


@dataclass
class _Slot:
    want: Shown | None = None
    steps: list[tuple[str, float, float]] = field(default_factory=list)      # (layer, fade, seconds until the next step)
    next_at: float = 0.0
    asked: str = ""                               # the layer asked last
    asked_at: float = 0.0
    fade: float = 20.0
    tries: int = 0
    lost: int = 0                                 # so often the game has thrown out the closest vanilla weather before the new one followed
    stain: str = ""                               # the last weather whose colours nothing has taken back yet
    clean_at: float = 0.0                         # when the weather asked last has done that, if it is one that does: see _washes


@dataclass
class Keeper:
    guests: bool = False
    slots: dict[tuple[str, str], _Slot] = field(default_factory=dict)
    refused: dict[tuple[str, str], float] = field(default_factory=dict)      # (sky, layer) the game did not show -> until then it is not asked for
    here: set[tuple[str, str]] = field(default_factory=set)                  # regions that are loaded now
    scene: bool = False                           # a cutscene is running: nobody knows whether the game takes a weather then, so none is given up for it
    _left: float = 0.0                            # seconds until everything has arrived, at the beginning of this turn: the same for every region

    def forget(self) -> None:
        """New map: the game has forgotten everything."""
        self.slots.clear()
        self.refused.clear()

    def forget_all_but(self, regions: Collection[tuple[str, str]]) -> None:
        self.slots = {key: slot for key, slot in self.slots.items() if key in regions}
        self.refused.clear()

    def given_up(self, sky: str, layer: str, now: float) -> bool:
        return now < self.refused.get((sky, layer), -1.0)

    def again(self, jumped: bool = True) -> None:
        """After a jump of the clock, or when somebody joined: ask for everything once more, at once. After a jump the game has thrown everything
        out, and the new weather begins again. When somebody joins it is there already: then the vanilla one is to be seen for a moment."""
        for slot in self.slots.values():
            if slot.asked == RESET_LAYER and slot.stain and (jumped or slot.steps or slot.want is _NOTHING):
                if not jumped:
                    continue                      # what follows is asked for in a moment anyway
                slot.asked = slot.stain           # the neutral one was thrown out before it had done its work
            if slot.want is not None and slot.want.layer:
                slot.steps, slot.next_at, slot.tries = self._way(slot, slot.want, min(slot.fade, 3.0), True, jumped), 0.0, 0

    def _way(self, slot: _Slot, want: Shown, fade: float, repeat: bool = False, begins: bool = True, melts: float = 0.0) -> list[tuple[str, float, float]]:
        """``melts``: the first weather that follows takes at least so many seconds, because something lies on the ground."""
        steps, old, slowly = [], slot.asked, max(fade, melts)
        if slot.stain and not want.layer.startswith("WTU_"):
            steps.append((RESET_LAYER, washing(slowly), washing(slowly) + 1.0))
        else:
            fade = slowly
        new = want.layer.startswith("WTU_")
        if new and self.guests and want.plain and (repeat or old != want.plain):
            if begins:
                steps.append((want.layer, fade, BEGINS))
            steps.append((want.plain, fade if begins else fade / 2, HAND_OVER))
        steps.append((want.layer, fade, 0.0))
        return steps

    def step(self, now: float, wanted: Iterable[tuple[Region, Shown | None]], fade: float, sky: Sky, melts: float = 0.0) -> None:
        wanted, self._left = list(wanted), sky.arrives_in()
        self.here = {region.key for region, _want in wanted}
        _one_by_one(lambda region, want: self._look_after(region, want, now, fade, sky, melts), wanted)

    def _look_after(self, region: Region, want: Shown | None, now: float, fade: float, sky: Sky, melts: float) -> None:
        slot = self.slots.setdefault(region.key, _Slot())
        if want is not None and self.given_up(region.sky, want.layer, now):
            want = Shown(want.plain, want.plain) if want.plain and not self.given_up(region.sky, want.plain, now) else None
        if want is None:
            if slot.want is not None:
                self._let_go(region, slot, fade, sky, now)
            return
        if slot.want is None or slot.want.layer != want.layer:
            # one that washes is on its way already: that is enough
            waits = not self._settle(region, slot, now) and _washes(slot.asked) and not want.layer.startswith("WTU_")
            slot.steps, slot.tries = self._way(slot, want, fade, melts=melts) if not want.layer == slot.asked == RESET_LAYER else [], 0
            if waits:
                slot.steps = slot.steps[1:]
            slot.next_at = slot.clean_at if waits else 0.0
            slot.fade = fade
        slot.want = want
        self._work(region, slot, now, sky)

    def _let_go(self, region: Region, slot: _Slot, fade: float, sky: Sky, now: float) -> None:
        slot.want, slot.steps = _NOTHING, []      # not None: this slot still has something to give back
        if not self._settle(region, slot, now):
            if slot.asked != RESET_LAYER:
                self._next_step(region, slot, now, sky, (RESET_LAYER, washing(fade), 0.0))
            return                                # the first call after it has arrived gives the sky back
        if now < slot.next_at:
            return
        if slot.asked:
            sky.give_back(region, slot.asked, fade)
        self.slots[region.key] = _Slot()

    def _work(self, region: Region, slot: _Slot, now: float, sky: Sky) -> None:
        if slot.steps:
            if now < slot.next_at:
                return
            if slot.want is not None and not slot.want.layer.startswith("WTU_") and _washes(slot.asked) and not self._settle(region, slot, now):
                slot.next_at = now + 0.5          # what follows would take the place of the one that takes the colours back
                return
            if slot.want is not None and slot.asked == slot.want.plain and region.shown.casefold() != slot.asked.casefold() and slot.lost < TRIES:
                slot.lost += 1                    # else a friend without the weather file would keep what the game has drawn
                slot.steps = self._way(slot, slot.want, slot.fade, True)
            self._next_step(region, slot, now, sky)
            return
        if region.shown.casefold() == slot.asked.casefold():
            slot.tries = slot.lost = 0
            return
        if self.scene:
            slot.asked_at = now
        if now - slot.asked_at < CHECK_AFTER:
            return
        slot.tries += 1
        if slot.tries >= TRIES:
            self.refused[region.sky, slot.asked] = now + AGAIN
            sky.give_back(region, slot.asked, 5.0)
            slot.want, slot.steps, slot.asked, slot.tries, slot.stain = None, [], "", 0, ""
            return
        assert slot.want is not None
        # the game has drawn another one. The whole way again: a friend without the weather file has that one now, too
        slot.steps = self._way(slot, slot.want, min(slot.fade, 5.0), True)
        self._next_step(region, slot, now, sky)

    def _settle(self, region: Region, slot: _Slot, now: float) -> bool:
        """Whether nothing of an earlier weather is left in the world. The game plays one weather after another, and after a jump of the clock it draws
        one of its own first: so what matters is when everything that was asked for has really arrived."""
        if slot.stain and (self.given_up(region.sky, RESET_LAYER, now) or _washes(slot.asked) and now >= slot.clean_at
                           and (self._left <= 0.5 or now >= slot.clean_at + PATIENCE)):
            slot.stain = ""
        return not slot.stain

    def _next_step(self, region: Region, slot: _Slot, now: float, sky: Sky, step: tuple[str, float, float] | None = None) -> None:
        layer, fade, wait = step or slot.steps[0]
        self._settle(region, slot, now)
        slot.next_at = now + NEXT_TRY             # if the game refuses: the step stays where it is, and comes again in a moment
        sky.request(region, layer, fade)
        if step is None:
            slot.steps.pop(0)
        if layer in LEAVES_TRACES:
            slot.stain = layer
        if _washes(layer):                        # it has to be there before anything else is asked for, or that takes its place in the queue
            slot.clean_at = now + max(wait, fade + 1.0, sky.arrives_in() + 1.0)
        slot.asked, slot.asked_at, slot.next_at = layer, now, now + wait

    def clean(self, now: float, regions: Iterable[Region], sky: Sky, fade: float) -> bool:
        """Before another base sky comes: weathers that colour the world are followed by the neutral one, and that has to be seen first,
        also when the clock jumps meanwhile. True when nothing of them is left."""
        here, self._left = list(regions), sky.arrives_in()
        if all([self._settle(region, slot, now) for region in here if (slot := self.slots.get(region.key)) is not None]):
            return True
        self.step(now, [(region, Shown(RESET_LAYER)) for region in here], washing(fade), sky)
        return False

    def due(self, now: float) -> bool:
        """The next step can be done now, before the next slow turn. A region that is not loaded any more has to wait until it comes back."""
        return any(slot.steps and now >= slot.next_at for key, slot in self.slots.items() if key in self.here)

    def out_of_reach(self, regions: Iterable[Region]) -> bool:
        """Whether a region that is not loaded now still has a weather of ours."""
        here = {region.key for region in regions}
        return any(slot.asked for key, slot in self.slots.items() if key not in here)

    def give_all_back(self, regions: Iterable[Region], sky: Sky, gone: bool = True) -> None:
        """The mod is switched off (``gone``), or another base sky comes: no time for a slow way back, the game itself has to end the last weather.
        Under another base sky nobody sees it any more, and the colours it leaves are the business of ``clean`` or of the next new weather. A region
        that is not loaded now cannot be told anything: its slot stays, and it is given back when it is there again."""
        def back(region: Region) -> None:
            slot = self.slots.get(region.key)
            if slot is not None and slot.asked:
                if not gone:
                    sky.give_back(region, slot.asked, 5.0, seen=False)
                elif slot.stain or slot.asked == RESET_LAYER:
                    sky.give_back(region, RESET_LAYER, 2.0, RESET_WAIT)
                else:
                    sky.give_back(region, slot.asked, 5.0)
            self.slots.pop(region.key, None)      # only now: what the game has refused is tried again
        _one_by_one(back, [(region,) for region in regions])
