"""The weather lottery: every weather has a number of tickets, the draw decides, and nothing wins twice in a row. Or, as a playlist,
one after another in the order in which they got their tickets; two tickets then mean twice as long."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

MOST = 10
# Everyday weather often, the spectacular ones as rare surprises.
DEFAULT = {"clear": 10, "pollen": 6, "foggy": 4, "light_rain": 6, "rain": 5, "heavy_rain": 3, "light_snow": 3, "snow": 2, "heavy_snow": 1,
           "light_dust": 3, "dust": 2, "heavy_dust": 1, "thunder_fury": 1, "dry_lightning": 1, "golden_hour": 2, "aurora": 1,
           "star_ocean": 1, "golden_rain": 1}


@dataclass
class Lottery:
    rng: random.Random = field(default_factory=random.Random)
    current: str = ""
    until: float = 0.0

    def draw(self, tickets: dict[str, int], minutes: tuple[float, float], now: float, in_order: bool = False) -> str:
        options, times = {name: count for name, count in tickets.items() if count > 0}, 1
        if in_order and options:
            names = list(options)
            self.current = names[(names.index(self.current) + 1) % len(names)] if self.current in options else names[0]
            times = options[self.current]
        else:
            if len(options) > 1:
                options.pop(self.current, None)
            self.current = self.rng.choices(list(options), list(options.values()))[0] if options else ""
        low, high = sorted(minutes)
        self.until = now + 60.0 * times * self.rng.uniform(max(low, 0.5), max(high, 0.5))
        return self.current

    def load(self, saved: Any, tickets: dict[str, int], now: float) -> None:
        """[name, minutes left] from the last time, when that weather still has a ticket. So a playlist goes on where it was."""
        name, left = saved if isinstance(saved, list) and len(saved) == 2 else ("", 0)
        self.current = name if isinstance(name, str) and tickets.get(name) and type(left) is int and 0 <= left <= 120 * MOST else ""
        self.until = now + 60.0 * left if self.current else 0.0

    def step(self, tickets: dict[str, int], minutes: tuple[float, float], now: float, in_order: bool = False) -> bool:
        if self.current and now < self.until:
            return False
        self.draw(tickets, minutes, now, in_order)
        return True


def chance(tickets: dict[str, int], name: str) -> float:
    total = sum(count for count in tickets.values() if count > 0)
    return max(0, tickets.get(name, 0)) / total if total else 0.0
