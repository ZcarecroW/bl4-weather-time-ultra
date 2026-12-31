"""What the mod says is what one sees. Somebody presses everything in any order, the game is paused, photos are taken, friends come and go,
the mod is switched off and on; then a referee compares what the settings promise with sky, clock, light and friends.

    python -I tests/test_truth.py            the plays of the test
    python -I tests/test_truth.py 500 40     40 other plays from number 500 on
"""

import random
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402
import surface  # noqa: E402
import test_monkey  # noqa: E402


def apart(a: float, b: float) -> float:
    """Seconds of the game's day."""
    return abs((a - b + 0.5) % 1.0 - 0.5) * se.DAY


class Referee:
    """Knows the texts of the window, not the code behind them."""

    def __init__(self, game: se.Session) -> None:
        self.game, self.wrong = game, []

    def say(self, right: bool, text: str) -> None:
        if not right:
            self.wrong.append(text)

    def look(self) -> list[str]:
        self.weather()
        self.time()
        self.window()
        self.special()
        self.game.run(15, 0.1)
        self.veil()
        for text in self.game.watch.complaints() if self.game.watch is not None else ():
            self.say(False, text)
        return self.wrong

    def weather(self) -> None:
        """"The upper one always wins": a story, your choice, the lottery, the game."""
        game, d, s = self.game, self.game.director, self.game.settings
        catalog = game.part("catalog")
        world = game.sky.sky == "ToD_World_P"
        story, held = d.teller.story is not None, d.mode == "hold"
        ruling = d.teller.look if story else d.look if held else d.lottery.current if s.lottery_on.value else d.lull if s.stories_on.value else ""
        base = catalog.LOOKS[ruling].base if ruling in catalog.LOOKS and world else ""
        self.say(not (s.lottery_on.value and not story and not held and not d.lottery.current and any(s.ticket_counts().values())), "the lottery draws nothing")
        new = ruling in catalog.LOOKS and catalog.LOOKS[ruling].needs_file and world and not (held and not story and s.region_looks())
        friends = new and not base and (not d.file or game.guests and s.similar.value)
        if friends:                               # "the sky of another region below it": the one for the place where he chose it
            fits = [catalog.resolve(ruling, "tod_world_p", climate, bool(s.world_logic.value), d.file) for climate in catalog.OPEN_CLIMATES]
            under = {shown.under for shown in fits if shown is not None}      # of the weather that the world logic makes of it there
            lies = {zone.base for zone in game.zones} - {zone.StartLayer for zone in game.zones} or {zone.base for zone in game.zones}
            if len({zone.base for zone in game.zones}) == 1 and len(lies & under) == 1:
                base = next(iter(lies & under))
        for zone in game.zones:
            own = game.swapped.get(str(zone._number), zone.StartLayer)
            self.say(zone.base == (base or own), f"base sky {zone.base}, wanted {base or own}")
        for shown_base in {zone.base for zone in game.zones}:
            climate = d._under[2] if friends and base else catalog.climate_of(game.sky.sky.casefold(), shown_base)
            look = s.region_looks().get(climate, ruling) if held and not story and world else ruling
            want = catalog.resolve(look, game.sky.sky.casefold(), climate, bool(s.world_logic.value), d.file) if look else None
            now = game.sky.weather.get(shown_base, "")
            if want is None:
                self.say(shown_base not in game.sky.held, f"{shown_base}: {now} stays, although the game decides")
                continue
            self.say(now == want.layer, f"{shown_base}: {now}, wanted {want.layer} for {look}")
            for friend in game.guests:
                seen = friend.weather.get(shown_base, "")
                right = want.layer if want.layer.casefold() in friend.layers else want.plain
                self.say(not right or seen == right, f"{shown_base}: a friend sees {seen}, wanted {right} for {look}")
                if want.layer.casefold() in friend.layers and friend.fading.get(shown_base, 0.0) <= 0.0 and game.sky.fading.get(shown_base, 0.0) <= 0.0:
                    mine, his = (sky.mix.get(shown_base, {}).get(want.layer, 0.0) for sky in (game.sky, friend))
                    self.say(abs(mine - his) < 0.05, f"{shown_base}: {want.layer} is {his:.2f} there for a friend who has the file, {mine:.2f} here")

    def special(self) -> None:
        """"The sky never looks like an ordinary day", as long as stories rule it and the weather file is there."""
        game, d, s, wonders = self.game, self.game.director, self.game.settings, self.game.part("wonders")
        text = ""
        for _ in range(3):                        # when the sun goes down, another one may need a minute
            rules = d.teller.telling or s.stories_on.value and s.told_stories() and d.mode == "free" and not s.lottery_on.value
            if not rules or not d.file or d.no_sky_for_stories:
                return
            here = game.sky.weather.get(d.place[1], "")
            when = wonders.NIGHT if game.part("daytime").is_night(game.sky.now) else wonders.DAY
            look = game.part("catalog").LOOKS.get(d.ruling)
            combined = look is not None and look.base and d.place[1] == look.base                          # a clear day under the sky of Elpis is none
            if (combined or here not in wonders.EVERYDAY) and not wonders.ordinary(d.ruling, d._spot, when):
                return
            text = f"an everyday sky: {here} for {d.ruling}, {when}, story {d.teller.story and d.teller.story.name}, at {d.place}"
            game.run(70, 0.1)
            game.arrive()
        self.say(False, text)

    def time(self) -> None:
        game, d, s, day = self.game, self.game.director, self.game.settings, self.game.part("daytime")
        story = d.teller.time if d.teller.time is not None and d.teller.time.moves else None
        before = game.sky.now
        game.run(4)
        now = game.sky.now
        went = ((now - before + 0.5) % 1.0 - 0.5) * se.DAY
        mode = s.clock_mode()
        if d.teller.time is not story and (d.teller.time is None or d.teller.time.moves):
            return                                # a story has taken the clock, or let go of it, while he looked
        if s.freeze.value:
            leans = d.world.soft or d.world._lead > 0.0                      # for a weather that has begun just now
            self.say(abs(went) < 0.5 or leans and -9.0 < went < 13.0, f"frozen, but the clock went {went:.1f} s")
            self.say(abs(apart(now, d.clock.frozen_at or 0.0)) < 20, "it stands somewhere else than it says")
        elif mode == "real":
            local = time.localtime()
            self.say(apart(now, day.fraction_of(local.tm_hour + local.tm_min / 60 + local.tm_sec / 3600)) < 5, "not the time of the PC")
        elif mode == "loop":
            start, end = s.number(s.loop_from), s.number(s.loop_to)
            self.say(day.in_loop(day.hour_of(now), start, end) or min(apart(now, day.fraction_of(start)), apart(now, day.fraction_of(end))) < 3, "outside of the loop")
        elif story is None:
            if s.skip_part() != "none":
                self.say(day.is_night(now) != (s.skip_part() == "night"), f"{s.skip_part()} is left out, and it is {day.clock_text(now)}")
            if day.is_night(before) == day.is_night(now):
                speed = 1.0 if mode == "game" else s.number(s.night_speed if day.is_night(now) else s.day_speed)
                rested = 3.2 * abs(speed)         # with friends the clock may rest for three seconds after a jump
                length = game.part("catalog").DAY_SECONDS.get(game.sky.sky.casefold(), se.DAY)
                went *= length / se.DAY if speed != 1.0 else 1.0
                step = 0.8 + 0.06 * abs(speed)    # it goes in steps of a tenth of a second, and one more or less may lie between the two looks
                self.say(4 * speed - rested - step <= went <= 4 * speed + step, f"speed {speed}: {went:.1f} s of the day in 4 s")
        own_speed = mode == "speed" and s.number(s.night_speed if day.is_night(now) else s.day_speed) != 1.0               # at 1x it is the game's own clock
        ours = s.freeze.value or mode in ("real", "loop") or story is not None or own_speed
        for friend in game.guests:                # in a cutscene the game itself lets the friends' clocks run on; it compares them now and then
            self.say(apart(friend.now, now) < max(4.0 if ours else 90.0, abs(went)), f"a friend has another time: {friend.now} and {now}")
        light, sky = game.sky.light, game.sky
        fast = abs(went) > 60
        self.say(fast or apart(light.seen[0], sky.shown[0]) < 16 / 1440 * se.DAY * 2, f"the light is {apart(light.seen[0], sky.shown[0]) / se.DAY * 1440:.0f} min behind")
        def behind() -> list[float]:
            return [apart(friend.light.seen[0], friend.shown[0]) / se.DAY * 1440 for friend in game.guests]

        if not ours and max(behind(), default=0) > 31:                       # who joins while the game's clock runs: the game needs its 70 seconds
            game.run(145, 0.1)
        for late in behind():
            self.say(fast or late < 40, f"a friend's light is {late:.0f} min behind ({mode}, {'' if s.freeze.value else 'not '}frozen, story time {story})")

    def veil(self) -> None:
        """Only while it is switched on, never strong, and only on friends."""
        game, d, s = self.game, self.game.director, self.game.settings
        for friend in game.guests:
            self.say(friend.pc.strongest <= 0.16, f"a veil of {friend.pc.strongest}")
            wanted = s.veil.value and d.file and (look := game.part("catalog").LOOKS.get(d.ruling)) is not None and look.needs_file
            self.say(wanted or not friend.pc.enabled or friend.pc.alpha == 0.0, f"a veil of {friend.pc.alpha} that nobody asked for")

    def window(self) -> None:
        """The first who is not idle decides, and the status line names him."""
        game, d, s = self.game, self.game.director, self.game.settings
        story, held = d.teller.story, d.mode == "hold"
        teller = d.teller.time
        if not s.freeze.value and s.clock_mode() in ("game", "speed"):
            self.say(d.deciding_time() == (1 if teller is not None and teller.moves else 2), "the wrong one is lit for the time")
        quiet = story is None and not held and not s.lottery_on.value and s.stories_on.value and d.lull
        wanted = 0 if story is not None or quiet else 1 if held else 2 if s.lottery_on.value and d.lottery.current else 3
        self.say(d.deciding() == wanted, "the wrong one is lit")
        text = d.status()
        self.say((d.title(story.name) if story is not None else d.chosen_names() if held else d.name(d.lottery.current) if wanted == 2 else d.name(d.lull) if quiet else d.t("game_weather")) in text, f"status: {text}")
        self.say(not s.freeze.value or d.stands_at() in d.who_time()[0][1], "frozen time says another time")


class TruthTest(unittest.TestCase):
    setUp, tearDown = test_monkey.MonkeyTest.setUp, test_monkey.MonkeyTest.tearDown
    travel, act = test_monkey.MonkeyTest.travel, test_monkey.MonkeyTest.act

    def more(self, game: se.Session, rng: random.Random) -> str:
        """What the other monkey does not know."""
        what = rng.choice(("pause", "photo", "photo alone", "off and on", "hitch", "wish in a scene", "mission", "boss", "no body", "ground", "ground", "ground"))
        if what == "pause" and not game.guests:
            game.pause(rng.uniform(1, 90), 0.1, rng.random() < 0.8)
            if rng.random() < 0.4:                # a key while the menu is open
                rng.choice([bind for bind in game.mod.keybinds if "(hold)" not in bind.identifier and "window" not in bind.identifier])()
                game.pause(rng.uniform(0.1, 30), 0.1)
        elif what == "photo" or what == "photo alone" and game.guests:
            game.package.window.close()
            game.photo_mode()
            game.run(rng.uniform(1.1, 5), 0.1)
            game.photo_time(rng.uniform(0, 23.9))
            game.run(rng.uniform(0.1, 9), 0.1)
            game.photo_ends()
        elif what == "photo alone":
            game.package.window.close()
            game.photo_mode()
            game.photo_frames(rng.uniform(1.1, 5), 0.1)
            game.photo_time(rng.uniform(0, 23.9))
            game.photo_frames(rng.uniform(0.1, 9), 0.1)
            game.photo_ends()
        elif what == "ground":                    # what falls where it does not belong, one after another
            game.settings.world_logic.value = False
            for look in rng.sample(("snow", "heavy_snow", "whiteout", "wall_of_dust", "heavy_dust", "sleet", "mud_rain", "noon_dust", "snow_in_summer", "spooky", "blood_rain", "clear",
                                    "ember_storm", "stardust", "rain"), rng.randint(1, 3)):
                game.director.wishes.append(lambda look=look: game.director.choose(look))
                game.run(rng.choice((1, 10, 40)), 0.1)
                if rng.random() < 0.2:
                    game.stand(rng.choice((0.0, 1000.0, 2000.0)))
        elif what == "off and on":
            game.mod.disable()
            game.run(rng.uniform(0.1, 20), 0.1)
            game.mod.enable()
        elif what == "mission":                   # sets the clock, some of them twice
            for _ in range(rng.randint(1, 2)):
                game.sky.jump(rng.random())
                game.run(rng.uniform(0.1, 6), 0.1)
        elif what == "no body":                   # a long scene, or the way back to life
            game.pc.Pawn, pawn = None, game.pc.Pawn
            game.run(rng.choice((1, 5, 30, 90)), 0.1)
            if rng.random() < 0.3:
                game.sky.jump(rng.random())
            game.pc.Pawn = pawn
        elif what == "boss" and game.sky.sky != "ToD_World_P":
            game.swap(rng.choice(("Phase_1", "Phase_2", "VotD_Vault")))
        elif what == "hitch":
            for _ in range(rng.randint(1, 4)):
                game.hitch(rng.uniform(0.3, 4))
        else:
            game.sky.bUseCinematicTimeOfDay = True
            game.run(1.1, 0.1)
            for _ in range(rng.randint(1, 3)):
                self.act(game, rng)
                game.sky.bUseCinematicTimeOfDay = True
            game.sky.bUseCinematicTimeOfDay = False
        game.run(rng.choice((0.1, 0.5, 2.0)), 0.1)
        return what

    def play(self, seed: int, rounds: int = 8) -> list[str]:
        """Empty when everything is as it should be."""
        rng, done = random.Random(seed), []
        game = se.Session(self.tmp, time=rng.random(), guests=rng.choice((0, 0, 1, 2)), file=rng.random() < 0.8)
        game.director.rng.seed(seed)
        s = game.settings
        s.stories_on.value, s.quiet.value, s.ask_first.value = rng.random() < 0.6, rng.choice((1, 3, 17)), rng.random() < 0.6
        s.quiet_on.value, s.similar.value, s.veil.value = rng.random() < 0.6, rng.random() < 0.7, rng.random() < 0.5
        s.fade.value = rng.choice((2, 5, 20))
        s.settle.value = (0, 15, 15, 45)[seed % 4]
        game.watch = surface.Warden(game)
        game.run(1.5)
        for _ in range(rounds):
            for _ in range(rng.randint(2, 7)):
                done.append(self.act(game, rng) if rng.random() < 0.75 else self.more(game, rng))
            window = game.package.window
            if window.question is not None:       # as long as he is asked, the clock may wait
                window.decide("no")
            window.close()
            game.run(s.number(s.fade) + 15, 0.1)  # a friend who has just joined gets everything after twelve seconds
            for _ in range(20):                   # a story that has just begun another weather, or a draw: wait until it is there
                busy = max((*game.sky.fading.values(), 0.0)) > 0 or game.steps_left or any(
                    max(slot.next_at, slot.clean_at) > game.director.played for slot in game.director.keeper.slots.values())             # and the neutral one does its work first
                if not busy:
                    break
                game.run(5, 0.1)
            game.arrive()
            for _ in range(20):                   # a new chapter has just begun: first the neutral weather, or for friends the one that everybody knows
                if not game.steps_left:
                    break
                game.run(2, 0.1)
            if wrong := Referee(game).look():
                return [f"{seed}: {text}" for text in wrong] + [f"   after {done[-9:]}"]
            if standins.ERRORS:
                return [f"{seed}: {standins.ERRORS[0][:300]}", f"   after {done[-9:]}"]
        return []

    def many(self, seeds: range) -> None:
        for seed in seeds:
            with self.subTest(seed=seed):
                self.assertEqual(self.play(seed), [])

    def test_truth_1(self) -> None:
        self.many(range(0, 6))

    def test_truth_2(self) -> None:
        self.many(range(6, 12))

    def test_truth_3(self) -> None:
        self.many(range(12, 18))

    def test_plays_that_found_something(self) -> None:
        """82010: a photo of the host while a story moves the clock, and the friend's world kept its light. The other two taught the referee to wait."""
        self.many((62010, 76005, 82010))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1].isdigit():
        first, many = map(int, sys.argv[1:])
        test = TruthTest()
        with tempfile.TemporaryDirectory(prefix="wtu_") as folder:
            test.tmp = Path(folder)
            for number in range(first, first + many):
                standins.ERRORS.clear()
                print("\n".join(test.play(number)) or f"{number}: right", flush=True)
    else:
        unittest.main()
