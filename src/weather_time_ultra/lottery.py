"""The weather lottery: every weather has a number of tickets, the draw decides, and nothing wins twice in a row."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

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

    def draw(self, tickets: dict[str, int], minutes: tuple[float, float], now: float) -> str:
        options = {name: count for name, count in tickets.items() if count > 0}
        if len(options) > 1:
            options.pop(self.current, None)
        self.current = self.rng.choices(list(options), list(options.values()))[0] if options else ""
        low, high = sorted(minutes)
        self.until = now + 60.0 * self.rng.uniform(max(low, 0.5), max(high, 0.5))
        return self.current

    def step(self, tickets: dict[str, int], minutes: tuple[float, float], now: float) -> bool:
        if self.current and now < self.until:
            return False
        self.draw(tickets, minutes, now)
        return True


def chance(tickets: dict[str, int], name: str) -> float:
    total = sum(count for count in tickets.values() if count > 0)
    return max(0, tickets.get(name, 0)) / total if total else 0.0
