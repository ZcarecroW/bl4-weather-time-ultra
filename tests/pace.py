"""How long the mod's own Python code takes, on this PC: the part of its cost that cost.py cannot see.

    python -I tests/pace.py [state ...] [--root FOLDER]      FOLDER: another copy of the project to compare with, for example of the last version

cost.py counts the questions to the game. Beside them there is plain Python, and in a mod that asks for little it is about as much. Here the same
play runs three times and the shortest time of each turn counts, so other programs hardly disturb. The simulated game answers in Python as well, so the
numbers are a little too large, and they belong to this PC: they compare two versions, they are no promise. Nothing here is a test: times are no
reason to fail.
"""

from __future__ import annotations

import argparse
import gc
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

FRAME = 1.0 / 60.0
STATES = ("calm", "stories", "own speed", "window:start", "window:weather", "window:stories", "window:lottery", "window:time", "window:settings")


def play(session: Any, state: str, seconds: float) -> list[float]:
    with tempfile.TemporaryDirectory(prefix="wtu_pace_") as folder:
        game = session.Session(Path(folder), guests=1)
        game.director.rng.seed(5)
        game.settings.stories_on.value = state == "stories"
        if state == "own speed":
            game.settings.clock.value, game.settings.day_speed.value = "Own speed", 4.0
        game.run(60.0, 0.05)
        if state.startswith("window:"):
            game.package.window.tab = state.partition(":")[2]
            game.package.open_the_window()
            game.run(2.0, FRAME)
        turns, plain = [], game.package._whole_turn

        def timed(now: float) -> None:
            begun = time.perf_counter()
            plain(now)
            turns.append(time.perf_counter() - begun)
        game.package._whole_turn = timed
        gc.collect()
        gc.disable()
        try:
            game.run(seconds, FRAME)
        finally:
            gc.enable()
        return turns


def saving(session: Any) -> list[float]:
    """Writing the settings file, 40 times, on the disk where this PC keeps its temporary files."""
    with tempfile.TemporaryDirectory(prefix="wtu_pace_") as folder:
        game, times = session.Session(Path(folder)), []
        game.run(3.0)
        for _ in range(40):
            begun = time.perf_counter()
            game.mod.save_settings()
            times.append(time.perf_counter() - begun)
            time.sleep(0.05)
        return times


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("states", nargs="*", metavar="state", help=", ".join(STATES))
    ask.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ask.add_argument("--seconds", type=float, default=10.0)
    wish = ask.parse_args()
    if unknown := set(wish.states) - set(STATES):
        sys.exit(f"no such state: {', '.join(sorted(unknown))}. There are: {', '.join(STATES)}")
    sys.path.insert(0, str(wish.root / "tests"))
    import session

    print(f"{'state':18}{'turns a second':>15}{'ms a second':>13}{'longest turn':>14}")
    for state in wish.states or STATES:
        runs = [play(session, state, wish.seconds) for _ in range(3)]
        best = [min(turn) for turn in zip(*runs)]
        print(f"{state:18}{len(best) / wish.seconds:15.1f}{1000 * sum(best) / wish.seconds:13.2f}{1000 * max(best):11.2f} ms")
    if not wish.states:
        times = saving(session)
        print(f"\nwriting the settings file: {1000 * statistics.median(times):.1f} ms, at worst {1000 * max(times):.1f} ms")


if __name__ == "__main__":
    main()
