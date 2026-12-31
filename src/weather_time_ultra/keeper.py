"""Keeps the wanted weather in every region, for every player.

Knows no game functions, only a ``Sky`` that can be asked. What it takes care of (all read in the game's code, docs/how-it-works.md):
- the game draws a new weather after each jump of the clock and on a new map: whatever is not ours any more is asked again;
- a player without the weather file ignores a name he does not know and keeps the weather before. So the new one is asked for, a moment
  later the closest vanilla one, and then the new one again. He moves to the vanilla one and stays there. Everybody else is on the way to
  the new one already, and the game remembers only the last weather that waits: nobody who has the file sees the vanilla one in between;
- some new weathers colour the snow or take the colours out of the picture. Before a vanilla weather follows, a neutral one sets
  everything back;
- a layer the game never shows (file missing after all) is given up after three tries instead of asking for ever, and so is the closest
  vanilla weather that stood in for it.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Protocol

from .catalog import LEAVES_TRACES, RESET_LAYER, Shown

HAND_OVER = 0.8                                   # seconds between the vanilla weather and the new one: enough for one update to every guest
BEGINS = 0.3                                      # and before that, until the new one has begun here
RESET_FADE, RESET_WAIT = 6.0, 7.0
CHECK_AFTER = 4.0
TRIES = 3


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
    def give_back(self, region: Region, layer: str, fade: float, stay: float = 1.0) -> None: ...


_NOTHING = Shown("")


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
    was: str = ""                                 # the weather before the neutral one,
    clean_at: float = 0.0                         # and until when its colours are still on their way out


@dataclass
class Keeper:
    guests: bool = False
    slots: dict[tuple[str, str], _Slot] = field(default_factory=dict)
    refused: set[tuple[str, str]] = field(default_factory=set)               # (sky, layer) the game does not know
    here: set[tuple[str, str]] = field(default_factory=set)                  # regions that are loaded now
    clean_at: float = 0.0                         # until then the neutral sky stays, see clean()

    def forget(self) -> None:
        """New map: the game has forgotten everything."""
        self.slots.clear()

    def again(self, jumped: bool = True) -> None:
        """After a jump of the clock, or when somebody joined: ask for everything once more, at once. After a jump the game has thrown everything
        out, and the new weather begins again. When somebody joins it is there already: then the vanilla one is to be seen for a moment."""
        for slot in self.slots.values():
            if slot.asked == RESET_LAYER and slot.was and (slot.steps or slot.want is _NOTHING):
                if not jumped:
                    continue                      # what follows is asked for in a moment anyway
                slot.asked = slot.was             # the neutral one was thrown out before it had done its work
            if slot.want is not None and slot.want.layer:
                slot.steps, slot.next_at, slot.tries = self._way(slot.asked, slot.want, min(slot.fade, 3.0), True, jumped), 0.0, 0

    def _way(self, old: str, want: Shown, fade: float, repeat: bool = False, begins: bool = True) -> list[tuple[str, float, float]]:
        steps = []
        if old in LEAVES_TRACES and not want.layer.startswith("WTU_"):
            steps.append((RESET_LAYER, RESET_FADE, RESET_WAIT))
        new = want.layer.startswith("WTU_")
        if new and self.guests and want.plain and (repeat or old != want.plain):
            if begins:
                steps.append((want.layer, fade, BEGINS))
            steps.append((want.plain, fade if begins else fade / 2, HAND_OVER))
        steps.append((want.layer, fade, 0.0))
        return steps

    def step(self, now: float, wanted: Iterable[tuple[Region, Shown | None]], fade: float, sky: Sky) -> None:
        wanted = list(wanted)
        self.here = {region.key for region, _want in wanted}
        for region, want in wanted:
            slot = self.slots.setdefault(region.key, _Slot())
            if want is not None and (region.sky, want.layer) in self.refused:
                want = Shown(want.plain, want.plain) if want.plain and (region.sky, want.plain) not in self.refused else None
            if want is None:
                if slot.want is not None:
                    self._let_go(region, slot, fade, sky, now)
                continue
            if slot.want is None or slot.want.layer != want.layer:
                slot.steps, slot.tries = self._way(slot.asked, want, fade) if not want.layer == slot.asked == RESET_LAYER else [], 0
                slot.next_at = slot.clean_at if slot.asked == RESET_LAYER and not want.layer.startswith("WTU_") else 0.0
                slot.fade = fade
            slot.want = want
            self._work(region, slot, now, sky)

    def _let_go(self, region: Region, slot: _Slot, fade: float, sky: Sky, now: float) -> None:
        slot.want, slot.steps = _NOTHING, []      # not None: this slot still has something to give back
        if slot.asked in LEAVES_TRACES and slot.asked != RESET_LAYER:
            sky.request(region, RESET_LAYER, RESET_FADE)
            slot.was, slot.asked, slot.next_at = slot.asked, RESET_LAYER, now + RESET_WAIT
            slot.clean_at = slot.next_at
            return                                # the next call after the wait gives the sky back
        if now < slot.next_at:
            return
        if slot.asked:
            sky.give_back(region, slot.asked, fade)
        self.slots[region.key] = _Slot()

    def _work(self, region: Region, slot: _Slot, now: float, sky: Sky) -> None:
        if slot.steps:
            if now < slot.next_at:
                return
            if slot.want is not None and slot.asked == slot.want.plain and region.shown.casefold() != slot.asked.casefold() and slot.lost < TRIES:
                slot.lost += 1                    # else a friend without the weather file would keep what the game has drawn
                slot.steps = self._way(slot.asked, slot.want, slot.fade, True)
            self._next_step(region, slot, now, sky)
            return
        if region.shown.casefold() == slot.asked.casefold():
            slot.tries = slot.lost = 0
            return
        if now - slot.asked_at < CHECK_AFTER:
            return
        slot.tries += 1
        if slot.tries >= TRIES:
            self.refused.add((region.sky, slot.asked))
            sky.give_back(region, slot.asked, 5.0)
            slot.want, slot.steps, slot.asked, slot.tries = None, [], "", 0
            return
        assert slot.want is not None
        # the game has drawn another one. The whole way again: a friend without the weather file has that one now, too
        slot.steps = self._way(slot.asked, slot.want, min(slot.fade, 5.0), True)
        self._next_step(region, slot, now, sky)

    @staticmethod
    def _next_step(region: Region, slot: _Slot, now: float, sky: Sky) -> None:
        layer, fade, wait = slot.steps.pop(0)
        sky.request(region, layer, fade)
        if layer == RESET_LAYER:
            slot.was, slot.clean_at = slot.asked if slot.asked in LEAVES_TRACES else "", now + RESET_WAIT
        slot.asked, slot.asked_at, slot.next_at = layer, now, now + wait

    def clean(self, now: float, regions: Iterable[Region], sky: Sky) -> bool:
        """Before another base sky comes: weathers that colour the world are followed by the neutral one, and that has to be seen first,
        also when the clock jumps meanwhile. True when nothing of them is left."""
        here = list(regions)
        slots = [slot for region in here if (slot := self.slots.get(region.key)) is not None]
        if any(slot.asked in LEAVES_TRACES for slot in slots):
            self.clean_at = now + RESET_WAIT
        self.clean_at = max(self.clean_at, *(slot.clean_at for slot in slots if slot.asked == RESET_LAYER), 0.0)
        if now >= self.clean_at:
            return True
        self.step(now, [(region, Shown(RESET_LAYER)) for region in here], RESET_FADE, sky)
        return False

    @property
    def busy(self) -> bool:
        """Something is due before the next slow turn. A region that is not loaded any more has to wait until it comes back."""
        return any(slot.steps for key, slot in self.slots.items() if key in self.here)

    def out_of_reach(self, regions: Iterable[Region]) -> bool:
        """Whether a region that is not loaded now still has a weather of ours."""
        here = {region.key for region in regions}
        return any(slot.asked for key, slot in self.slots.items() if key not in here)

    def give_all_back(self, regions: Iterable[Region], sky: Sky) -> None:
        """The mod is switched off, or another base sky comes: no time for a slow way back, the game itself has to end the last weather. A
        region that is not loaded now cannot be told anything: its slot stays, and it is given back when it is there again."""
        for region in regions:
            slot = self.slots.pop(region.key, None)
            if slot is not None and slot.asked:
                if slot.asked in LEAVES_TRACES or slot.asked == RESET_LAYER:
                    sky.give_back(region, RESET_LAYER, 2.0, RESET_WAIT)
                else:
                    sky.give_back(region, slot.asked, 5.0)
