"""The clock, without the game: hours and fractions of the game's day, and what the time should do next.

The game counts a day as a fraction 0..1 of 6730 seconds that starts in the morning. Players think in hours, so the fraction is
mapped to a 24 hour clock at the points where the sky says so: sunrise 6:00, noon 12:00, sunset 20:00, midnight.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

DAY_SECONDS = 6730.0
NIGHT_FROM, NIGHT_TO = 5220.0, 6580.0            # the game's own states: Evening ends, Morning begins
DAWN, NIGHTFALL = 6590.0 / DAY_SECONDS, 5230.0 / DAY_SECONDS
# (second of the cycle, hour), from midnight to midnight
_ANCHORS = ((5970.0, 0.0), (6640.0, 6.0), (9337.0, 12.0), (11910.0, 20.0), (12700.0, 24.0))
MOMENTS = {"midnight": 0.0, "small_hours": 1.5, "witching": 3.0, "before_dawn": 4.6, "dawn": 5.6, "sunrise": 6.2, "morning": 8.0,
           "forenoon": 10.0, "noon": 12.0, "early_afternoon": 14.0, "afternoon": 16.0, "late_afternoon": 17.5, "golden": 19.0, "sunset": 19.7,
           "dusk": 20.1, "nightfall": 20.7, "night": 22.0, "late_night": 23.2}
SAME = 2e-4                                      # about one second of the game's day
STEP_BACK = 1.0 / DAY_SECONDS                    # 0.05 degrees of sun
A_HAIR = 2e-4                                    # so far a clock may slip back over the border of the night and still count as over it: see Clock._dark_now
_PHASES = ((400.0, "Day"), (4800.0, "Evening"), (5220.0, "Night"), (6580.0, "Morning"))     # when the game's own states begin


def hour_of(fraction: float) -> float:
    second = (fraction % 1.0) * DAY_SECONDS
    if second < _ANCHORS[0][0]:
        second += DAY_SECONDS
    for (s0, h0), (s1, h1) in zip(_ANCHORS, _ANCHORS[1:]):
        if second <= s1:
            return (h0 + (second - s0) / (s1 - s0) * (h1 - h0)) % 24.0
    return 0.0


def fraction_of(hour: float) -> float:
    hour %= 24.0
    for (s0, h0), (s1, h1) in zip(_ANCHORS, _ANCHORS[1:]):
        if hour <= h1:
            return ((s0 + (hour - h0) / (h1 - h0) * (s1 - s0)) / DAY_SECONDS) % 1.0
    return 0.0


def is_night(fraction: float) -> bool:
    return NIGHT_FROM <= (fraction % 1.0) * DAY_SECONDS < NIGHT_TO


def phase(fraction: float) -> str:
    """The game's word for this part of the day."""
    second = (fraction % 1.0) * DAY_SECONDS
    return next((word for begin, word in reversed(_PHASES) if second >= begin), "Morning")


def goes_on(start: float, before: float) -> bool:
    """The game keeps only the part of the day and begins it anew with every start and every map. True when the clock can go on where
    it stood instead: the same part of the day, so a time that the story has set is left alone."""
    return phase(start) == phase(before) and abs(distance(start, before)) > 0.003


def hour_text(hour: float) -> str:
    minutes = int(hour * 60.0 + 0.5) % 1440
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def clock_text(fraction: float) -> str:
    return hour_text(hour_of(fraction))


def in_loop(hour: float, start: float, end: float) -> bool:
    """Whether a clock that goes to and fro between two times comes past this hour."""
    first = fraction_of(start)
    return (fraction_of(hour) - first) % 1.0 <= (fraction_of(end) - first) % 1.0


def distance(a: float, b: float) -> float:
    """Shortest way from a to b around the day, -0.5..0.5."""
    return (b - a + 0.5) % 1.0 - 0.5


class Do(Enum):
    RUN = "run"          # the game's own clock runs
    HOLD = "hold"        # the clock stands at the fraction
    MOVE = "move"        # a small step to the fraction; the clock of the game stands meanwhile
    JUMP = "jump"        # a big step


@dataclass(frozen=True)
class Order:
    do: Do
    at: float
    then_run: bool = False                        # after a jump the clock goes on by itself
    by_hand: bool = False                         # the player pulls the sun, or holds rewind or forward
    on_the_way: bool = False                      # the clock only stands until its next step
    told: bool = False                            # a story lets it stand
    back: bool = False                            # a jump to where this clock belongs, no wish of the player


@dataclass
class StoryTime:
    """What a story does with the clock. Only followed while the player has not taken the time himself."""
    speed: float = 1.0
    stop: bool = False
    goal: float | None = None                     # fraction to reach
    seconds: float = 0.0                          # 0 = jump

    @property
    def moves(self) -> bool:
        """False once it has reached its goal: from then on the clock runs as it always does."""
        return self.stop or self.goal is not None or abs(self.speed - 1.0) > 1e-3


@dataclass
class Clock:
    """mode: game, freeze, speed, real, loop. ``step`` is asked again and again and never keeps a wish of its own."""
    mode: str = "game"
    frozen_at: float | None = None
    day_speed: float = 1.0
    night_speed: float = 1.0
    skip: str = "none"                            # none, night, day
    loop_from: float = 18.0                       # hours
    loop_to: float = 21.0
    loop_speed: float = 1.0
    scrub: int = 0                                # -1 rewind, 1 forward
    scrub_hours: float = 1.5                      # hours of the clock per real second
    day_length: float = DAY_SECONDS
    story: StoryTime | None = None
    jump_to: float | None = None                  # a wish of the player, done once
    drag: float | None = None                     # the sun hangs on the player's mouse
    soft: bool = False                            # a weather is on its way: nothing may jump now that can wait
    at_once: bool = False                         # the player has just chosen what to leave out: that does not wait
    _way: int = field(default=1, repr=False)
    _was_scrubbing: bool = field(default=False, repr=False)
    _owed: float = field(default=0.0, repr=False)                            # seconds that the way back of a loop has not gone yet
    _dark: bool = field(default=False, repr=False)                           # day or night, as far as its speed goes

    def freeze(self, at: float) -> None:
        self.mode, self.frozen_at = "freeze", at % 1.0

    def go(self, at: float) -> None:
        """The player picks a time: a frozen clock stands there from now on, a running one goes on from there."""
        self.jump_to = at % 1.0
        if self.mode == "freeze":
            self.frozen_at = self.jump_to

    def goes_forward(self, now: float, seconds: float) -> bool:
        """Whether this clock will go forward during the next seconds, at least as fast as in the game."""
        if self.drag is not None or self.scrub or self.mode in ("freeze", "real"):
            return False
        if self.mode == "speed":
            return (self.night_speed if is_night(now) else self.day_speed) >= 1.0
        if self.mode == "loop":
            start = fraction_of(self.loop_from)
            return self._way > 0 and self.loop_speed >= 1.0 and (now - start) % 1.0 + seconds / self.day_length <= (fraction_of(self.loop_to) - start) % 1.0
        return True

    def step(self, now: float, dt: float, real_hour: float) -> Order:
        """now: the fraction the game shows; dt: real seconds since the last call."""
        now %= 1.0
        if self.drag is not None:
            self._was_scrubbing, self.jump_to = True, None
            return Order(Do.MOVE, self.drag % 1.0, by_hand=True)
        if self.scrub:
            self._was_scrubbing, self.jump_to = True, None
            target = fraction_of(hour_of(now) + self.scrub * self.scrub_hours * dt)
            return Order(Do.MOVE, target, by_hand=True)
        if self._was_scrubbing:
            self._was_scrubbing = False
            if self.mode == "freeze":
                self.frozen_at = now
        if self.jump_to is not None and self.mode != "real":
            target, self.jump_to = self.jump_to, None
            return Order(Do.JUMP, target, then_run=self.mode == "game")
        self.jump_to = None
        if self.mode == "freeze":
            if self.frozen_at is None:
                self.frozen_at = now
            return self._to(now, self.frozen_at, Do.HOLD)
        if self.mode == "real":
            target = fraction_of(real_hour)       # it knows whole seconds: in between there is nothing to move
            return Order(Do.HOLD, now, on_the_way=True) if abs(distance(now, target)) < 1e-6 else self._to(now, target, Do.MOVE)
        if self.mode == "loop":
            return self._loop(now, dt)
        if self.story is not None and (order := self._tell(now, dt)) is not None:
            return order
        if self.story is None and self.skip != "none" and (self.at_once or not self.soft) and is_night(now) == (self.skip == "night"):
            wish, self.at_once = self.at_once, False
            return Order(Do.JUMP, DAWN if self.skip == "night" else NIGHTFALL, then_run=True, back=not wish)
        self.at_once = False
        return self._run(now, dt, 1.0)

    # --- the parts
    def _to(self, now: float, target: float, near: Do) -> Order:
        return Order(near, target) if abs(distance(now, target)) < 0.01 else Order(Do.JUMP, target, back=True)

    def _dark_now(self, now: float) -> bool:
        """While friends get new light the time sinks by a hair with each step (game.py). At dusk that is enough to make it day again: with two speeds the clock
        then went to and fro over the border for minutes, and each time all light was made anew. So whoever has come over it stays over it."""
        if (dark := is_night(now)) != self._dark and is_night((now + A_HAIR) % 1.0) != self._dark:
            self._dark = dark
        return self._dark

    def _run(self, now: float, dt: float, factor: float) -> Order:
        speed = factor
        if self.mode == "speed":
            speed *= self.night_speed if self._dark_now(now) else self.day_speed
        if abs(speed - 1.0) < 1e-3:
            return Order(Do.RUN, now)
        if speed <= 0.0:
            return Order(Do.HOLD, now)
        return Order(Do.MOVE, (now + dt * speed / self.day_length) % 1.0)

    def _loop(self, now: float, dt: float) -> Order:
        """Back and forth between two times, so nothing ever jumps in the sky. The way back goes in steps of STEP_BACK: with every time
        that is earlier than the last one the game makes new light, on every PC, and ten times a second is ten times more than one sees."""
        start, end = fraction_of(self.loop_from), fraction_of(self.loop_to)
        span = (end - start) % 1.0
        if span < SAME:
            return self._to(now, start, Do.HOLD)
        place = (now - start) % 1.0
        if place > span + 0.01 and place < 1.0 - 0.01:
            self._way = 1
            return Order(Do.JUMP, start, back=True)
        if place > 0.5 + span / 2:
            place = 0.0                           # a hair before the start
        if self._way < 0 and self.soft:
            return Order(Do.HOLD, now, on_the_way=True)                      # a weather only comes under a sky that goes forward: with a clock that went back meanwhile
        self._owed += dt                          # the two would be hours apart
        step = self._owed * max(self.loop_speed, 0.01) / self.day_length
        if self._way < 0 and step < min(STEP_BACK, place):
            return Order(Do.HOLD, now, on_the_way=True)
        self._owed = 0.0
        place += self._way * step
        if place >= span:
            place, self._way = span, -1
        elif place <= 0.0:
            place, self._way = 0.0, 1
        return Order(Do.MOVE, (start + place) % 1.0)

    def _tell(self, now: float, dt: float) -> Order | None:
        told = self.story
        if told is None:
            return None
        if told.goal is not None:
            way = distance(now, told.goal)
            if told.seconds <= 0.0 or abs(way) <= SAME:
                goal, told.goal = told.goal, None
                return Order(Do.JUMP if abs(way) > 0.01 else Do.MOVE, goal, then_run=not told.stop)
            share = min(1.0, dt / told.seconds)
            told.seconds -= dt
            return Order(Do.MOVE, (now + way * share) % 1.0)
        if told.stop:
            return Order(Do.HOLD, now, told=True)
        return self._run(now, dt, told.speed) if abs(told.speed - 1.0) > 1e-3 else None
