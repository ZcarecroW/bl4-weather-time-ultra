"""What the mod asks of the game, counted in the simulated session: the part of its cost that tests can see.

    python -I tests/cost.py [-v]       table for every state of the mod

Time cannot be measured without the game, but touches of the game can be counted, and nearly all of the time goes there: Python code
between two touches takes a fraction of a microsecond. ``PRICE`` holds microseconds per touch. It follows the measurements that the
authors of bl4-fix published for the running game (a function call about 10, ``get_pc`` with its three reads 10 to 13); where nobody
measured, the number is a careful guess. So the table compares versions and finds waste. The truth is what ``wtu`` says in the game.
"""

from __future__ import annotations

import sys
import tempfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session  # noqa: E402
import standins  # noqa: E402

PRICE = {"call": 10.0, "read": 4.0, "write": 8.0, "struct": 5.0, "find": 3.0, "build": 30.0}
FRAME = 1.0 / 60.0
COUNTS: Counter[str] = Counter()
BY_NAME: Counter[str] = Counter()
_get, _set = object.__getattribute__, object.__setattr__


def count(kind: str, name: str, times: int = 1) -> None:
    COUNTS[kind] += times
    BY_NAME[f"{kind} {name}"] += times
    standins.CURRENT.game._now += PRICE[kind] * times / 1e6                 # the clock of the simulated game goes on meanwhile


def _by_the_mod() -> bool:
    return sys._getframe(2).f_globals.get("__name__", "").startswith("weather_time_ultra")


def _read(self: Any, name: str) -> Any:
    if name[:1] != "_" and name != "Class" and _by_the_mod():
        function = name.startswith(("Set", "Get", "Is", "Add", "Has", "K2_", "OnRep_", "Force", "Transition", "Remove", "MapKey"))
        if name != "IsInputKeyDown":                                      # counted when it is called, see start()
            count("call" if function else "read", name)
    return _get(self, name)


def _write(self: Any, name: str, value: Any) -> None:
    if name[:1] != "_" and _by_the_mod():
        count("write", name)
    _set(self, name, value)


class Library(session.Library):
    def GetVectorParameterValue(self, *args: Any) -> Any:
        count("read", "LinearColor", 4)
        return super().GetVectorParameterValue(*args)

    def __getattribute__(self, name: str) -> Any:
        if name[:1].isupper() and name != "Class" and _by_the_mod():
            count("call", name)
        return super().__getattribute__(name)


def start(**named: Any) -> session.Session:
    """A session that counts. Only for processes of their own: it changes the stand-ins for good."""
    standins.Thing.__getattribute__, standins.Thing.__setattr__ = _read, _write
    session.ClassPath.ClassDefaultObject = property(lambda self: Library(self))
    folder = tempfile.TemporaryDirectory(prefix="wtu_cost_")
    game = session.Session(Path(folder.name), **named)
    game.keep = folder                                                    # goes with the game
    sdk = sys.modules["unrealsdk"]
    for name, kind in (("find_class", "find"), ("find_object", "find"), ("make_struct", "struct"), ("construct_object", "build")):
        def counted(*args: Any, _plain: Any = getattr(sdk, name), _kind: str = kind, **fields: Any) -> Any:
            count(_kind, str(args[0]))
            return _plain(*args, **fields)
        setattr(sdk, name, counted)
    is_down = game.pc.IsInputKeyDown
    game.pc.IsInputKeyDown = lambda key: (count("call", "IsInputKeyDown"), is_down(key))[1]
    for name, module in list(sys.modules.items()):
        if name.partition(".")[0] == "weather_time_ultra" and hasattr(module, "get_pc"):
            module.get_pc = lambda **_named: (count("read", "get_pc", 3), standins.CURRENT.game.pc)[1]
    return game


class Bill:
    """Average and worst frame of a stretch of play, in milliseconds."""

    def __init__(self, game: session.Session, seconds: float) -> None:
        COUNTS.clear()
        BY_NAME.clear()
        frames = [self._frame(game) for _ in range(round(seconds / FRAME))]
        self.average, self.worst = sum(frames) / len(frames), max(frames)
        self.a_second = {kind: number / seconds for kind, number in COUNTS.most_common()}
        self.names = {name: number / seconds for name, number in BY_NAME.most_common()}

    @staticmethod
    def _frame(game: session.Session) -> float:
        before = Counter(COUNTS)
        game.run(FRAME, FRAME)
        return sum(PRICE[kind] * number for kind, number in (COUNTS - before).items()) / 1000.0


def _window(tab: str) -> Callable[[session.Session], None]:
    def run(game: session.Session) -> None:
        game.package.window.tab = tab
        game.package.open_the_window()
        game.run(1.0, FRAME)
    return run


def _own_speed(game: session.Session) -> None:
    game.settings.clock.value, game.settings.day_speed.value = "Own speed", 4.0
    game.run(5.0)


STATES: dict[str, Callable[[session.Session], None]] = {
    "nothing chosen": lambda game: None,
    "a weather chosen": lambda game: game.do(lambda: game.director.choose("heavy_rain"), 40.0),
    "time frozen": lambda game: game.do(game.director.toggle_freeze, 40.0),
    "own speed": _own_speed,
    "alone": lambda game: None,
    "alone, own speed": _own_speed,
    **{f"window open: {tab}": _window(tab) for tab in ("start", "weather", "stories", "lottery", "time", "settings")},
}


def in_state(name: str) -> session.Session:
    game = start(guests=0 if "alone" in name else 1)                      # alone the game can be paused, and the mod has to ask for that
    game.settings.stories_on.value = False
    game.run(3.0)
    STATES[name](game)
    return game


def main() -> None:
    print(f"{'state':26}{'per frame':>12}{'worst':>10}   touches a second")
    for name in STATES:
        bill = Bill(in_state(name), 10.0)
        print(f"{name:26}{bill.average:9.3f} ms{bill.worst:7.2f} ms   " + ", ".join(f"{n:.0f} {kind}" for kind, n in bill.a_second.items()))
        if "-v" in sys.argv:
            print("".join(f"{'':30}{n:8.1f}  {touch}\n" for touch, n in list(bill.names.items())[:14]), end="")
    print()
    for tab in ("start", "weather", "stories", "lottery", "time", "settings"):
        game = in_state("nothing chosen")
        game.package.window.tab = tab
        game.package.open_the_window()
        opened = Bill(game, 1.0)
        game.package.window._do(game.pc, lambda: None, game._now)
        COUNTS.clear()
        game.package.window._do(game.pc, game.director.toggle_freeze, game._now)
        click = sum(PRICE[kind] * number for kind, number in COUNTS.items()) / 1000.0
        print(f"open the tab {tab:13}{opened.worst:6.2f} ms in the worst frame, then a click {click:.2f} ms")


if __name__ == "__main__":
    main()
