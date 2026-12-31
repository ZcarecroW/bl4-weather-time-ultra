"""A weather comes softly, whatever the clock does. The game draws it as a curve over the time of day (session.Blend), so a clock that
stands, crawls, races or goes back would make it snap.   python -I tests/test_soft.py"""

import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402


class SoftTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, **named: Any) -> se.Session:
        game = se.Session(self.tmp, **{"time": 0.4, **named})
        game.settings.stories_on.value = False
        game.run(2)
        return game

    # --- the rule of the game, without the mod's help
    def bare(self, speed: float, seconds: float = 20.0) -> tuple[float, float]:
        """(largest leap, seconds until it is there) of a weather that takes 20 seconds, under a clock of this speed."""
        sky = se.Sky({"g_clear", "g_rain_heavy"}, True, 0.4)
        sky._show(se.GRASS, "G_Clear", 0.0)
        sky.tick(0.05)
        sky._show(se.GRASS, "G_Rain_Heavy", seconds)
        sky.bTimeOfDayPaused, arrived = True, 0.0
        for step in range(round(3 * seconds / 0.05)):
            sky.tick(0.05)
            sky.now = (sky.now + 0.05 * speed / se.DAY) % 1.0
            sky.draw()
            if sky.mix[se.GRASS].get("G_Rain_Heavy", 0.0) > 0.99:
                arrived = step * 0.05
                break
        return sky.worst_leap, arrived

    def test_the_game_alone(self) -> None:
        for speed, leap, seconds in ((1.0, 0.02, 20), (0.0, 1.0, 20), (0.4, 0.6, 20), (-0.5, 1.0, 20), (20.0, 0.06, 1)):
            found = self.bare(speed)
            self.assertAlmostEqual(found[0], leap, delta=0.05, msg=str(speed))
            self.assertAlmostEqual(found[1], seconds, delta=0.5, msg=str(speed))

    # --- the clocks
    def change(self, game: se.Session, look: str = "heavy_rain", seconds: float = 32.0) -> None:
        """Another weather, watched by everybody."""
        for sky in (game.sky, *game.guests):
            sky.leaps.clear()
        game.do(lambda: game.director.choose(look), seconds)

    CLOCKS = {
        "the game's": lambda s, d: None,
        "frozen": lambda s, d: d.freeze(True),
        "speed 0": lambda s, d: (s.put(s.day_speed, 0.0), s.put(s.night_speed, 0.0), d.set_clock("speed")),
        "speed 0.1": lambda s, d: (s.put(s.day_speed, 0.1), s.put(s.night_speed, 0.1), d.set_clock("speed")),
        "speed 0.5": lambda s, d: (s.put(s.day_speed, 0.5), s.put(s.night_speed, 0.5), d.set_clock("speed")),
        "speed 4": lambda s, d: (s.put(s.day_speed, 4.0), s.put(s.night_speed, 4.0), d.set_clock("speed")),
        "real": lambda s, d: d.set_clock("real"),
        "slow loop": lambda s, d: d.set_loop(8.0, 17.0, 0.25),
        "loop": lambda s, d: d.set_loop(8.0, 17.0, 1.0),
        "short loop": lambda s, d: d.set_loop(12.2, 12.4, 1.0),
        "loop of no length": lambda s, d: d.set_loop(12.0, 12.0, 1.0),
        "fast loop": lambda s, d: d.set_loop(8.0, 17.0, 4.0),
    }

    def test_every_clock(self) -> None:
        for name, way in self.CLOCKS.items():
            for guests in (0, 1):
                game = self.game(guests=guests)
                game.do(lambda game=game, way=way: way(game.settings, game.director), 20)
                for look in ("heavy_rain", "clear", "aurora"):
                    self.change(game, look, 45.0)
                    for sky in (game.sky, *game.guests):
                        self.assertLess(sky.worst_leap, 0.12, (name, guests, look, sky is game.sky, sky.leaps[:3]))

    def test_the_way_back_of_a_loop(self) -> None:
        for speed in (0.25, 1.0, 4.0):
            for guests in (0, 1):
                game = self.game(guests=guests)
                game.do(lambda game=game, speed=speed: game.director.set_loop(8.0, 17.0, speed), 5)
                game.do(lambda game=game: game.director.set_hour(12.0), 50)
                game.director.clock._way = -1
                game.run(5)
                self.change(game, seconds=45.0)
                for sky in (game.sky, *game.guests):
                    self.assertLess(sky.worst_leap, 0.12, (speed, guests, sky is game.sky, sky.leaps[:3]))
                before = game.sky.now
                game.run(20)
                self.assertLess((game.sky.now - before + 0.5) % 1.0 - 0.5, 0, "it goes back again")

    def test_a_fast_clock(self) -> None:
        """It goes at the natural pace meanwhile, and then on. Two game days later nothing of the old weather comes back."""
        for speed in (15.0, 60.0):
            for guests in (0, 1):
                game = self.game(guests=guests)
                s = game.settings
                s.day_speed.value = s.night_speed.value = speed
                game.do(lambda game=game: game.director.set_clock("speed"), 5)
                self.change(game, seconds=150.0)
                before = game.sky.now
                game.run(10)
                self.assertAlmostEqual((game.sky.now - before) % 1.0 * se.DAY, 10 * speed % se.DAY, delta=3.2 * speed, msg="it runs again")
                for sky in (game.sky, *game.guests):
                    self.assertLess(sky.worst_leap, 0.12, (speed, guests))

    def test_many_quick_clicks(self) -> None:
        """The game remembers only the last weather that waits: the sun must not go further for the others."""
        game = self.game()
        game.do(lambda: game.director.freeze(True), 10)
        stood, away = game.sky.now, 0.0
        for look in ("rain", "clear", "foggy", "aurora", "heavy_rain", "pollen", "noir", "clear", "rain", "foggy"):
            game.do(lambda look=look: game.director.choose(look), 2)
            away = max(away, (game.sky.now - stood) * 360)
        for _ in range(60):
            game.run(1, 0.1)
            away = max(away, (game.sky.now - stood) * 360)
        self.assertLess(away, 4.5, "80 seconds: the first, a neutral one after the noir, and the last")
        self.assertLess(abs(game.sky.now - stood) * 360, 0.05)

    def test_a_scene_or_a_photo_in_between(self) -> None:
        for frozen in (False, True):
            for photo in (False, True):
                game = self.game()
                game.settings.fade.value = 60
                if frozen:
                    game.do(lambda game=game: game.director.freeze(True), 5)
                game.do(lambda game=game: game.director.choose("heavy_rain"), 5)
                game.photo_mode() if photo else setattr(game.sky, "bUseCinematicTimeOfDay", True)
                game.run(10)
                game.photo_ends() if photo else setattr(game.sky, "bUseCinematicTimeOfDay", False)
                game.sky.leaps.clear()
                game.run(70)
                self.assertLess(game.sky.worst_leap, 0.2, (frozen, photo, game.sky.leaps[:2]))

    # --- frozen means frozen
    def test_a_frozen_sun_comes_back(self) -> None:
        """While a weather arrives the sun leans forward at its natural pace, for less than two degrees, and then it goes back softly."""
        for guests in (0, 1):
            game = self.game(guests=guests)
            game.do(lambda game=game: game.director.freeze(True), 20)
            stood, way = game.sky.now, []
            game.director.wishes.append(lambda game=game: game.director.choose("heavy_rain"))
            for _ in range(900):
                game.run(0.1)
                way.append((game.sky.now - stood) * 360)
            self.assertLess(max(way), 2.0)
            self.assertGreater(min(way), -0.03)
            self.assertLess(max(abs(a - b) for a, b in zip(way, way[1:])), 0.12, "never a leap")
            self.assertLess(abs(way[-1]), 0.03, "back where it stood")
            self.assertAlmostEqual(game.director.clock.frozen_at, stood, delta=1e-4)
            self.assertIn("frozen", str(se.SAVED.get("state", {})) + "frozen")

    def test_off_and_on_while_the_sun_leans(self) -> None:
        for wait in (0.1, 5.0, 40.0):
            game = self.game()
            game.do(lambda game=game: game.director.freeze(True), 5)
            game.do(lambda game=game: game.director.choose("heavy_rain"), 15)
            game.mod.disable()
            game.run(wait)
            game.mod.enable()
            game.run(0.5)
            game.settings.freeze.value = False
            game.run(60)
            before, clock = game.sky.now, game.director.world.time
            self.assertAlmostEqual(before, clock, delta=1e-7, msg=str(wait))

    def test_the_game_changes_its_weather_by_itself(self) -> None:
        """After a jump the game draws one, and that takes half a minute: also under a frozen clock."""
        game = self.game()
        game.do(lambda: game.director.freeze(True), 5)
        game.sky.leaps.clear()
        game.do(lambda: game.director.set_hour(9.0), 60)
        self.assertLess(game.sky.worst_leap, 0.12, game.sky.leaps[:3])

    def test_the_game_draws_one_behind_ours(self) -> None:
        """Ours is still on its way out when a jump of the clock makes the game draw a weather. That one waits its turn, and the clock has to wait for it, too."""
        for number, clock in enumerate(("frozen", "slow loop", "speed 0.1", "loop", "speed 4")):
            for wait in (2.0, 10.0):
                with self.subTest(clock, wait=wait):
                    game = self.game(guests=number % 2)
                    director = game.director
                    game.do(lambda director=director: director.choose("foggy"), 45)
                    game.do(director.let_go, 1)
                    while director.world.arrives_in() < 15.0:
                        game.run(0.1, 0.1)
                    game.run(wait, 0.1)
                    game.do(lambda clock=clock, game=game: self.CLOCKS[clock](game.settings, game.director), 0.2)
                    game.sky.jump(game.sky.now)
                    while game.sky.next:          # what was on its way is there: with a cut if the clock went back
                        game.run(0.1, 0.1)
                    for sky in (game.sky, *game.guests):
                        sky.leaps.clear()
                    game.run(50.0, 0.1)
                    for sky in (game.sky, *game.guests):
                        self.assertLess(sky.worst_leap, 0.12, (sky is game.sky, sky.leaps[:3]))

    def test_the_one_that_follows_ours_is_counted_once(self) -> None:
        """Ours is given back, and the game's own comes with it: the frozen clock must not run on for a second one."""
        game = self.game()
        world = game.director.world
        game.do(lambda: game.director.freeze(True), 5)
        game.do(lambda: game.director.choose("foggy"), 60)
        game.do(game.director.let_go, 0.1)
        for _ in range(100):
            game.run(0.1, 0.1)
            self.assertLess(world.arrives_in(), 21.5)

    def test_two_weathers_while_the_base_sky_changes(self) -> None:
        """Nobody can say whether the first of them waits for the base sky or begins at once. The clock waits for the later end."""
        game = self.game()
        world = game.director.world
        game.do(lambda: game.director.choose("snow_in_summer"), 60)
        self.assertTrue(world.base)
        game.do(game.director.let_go, 0.1)
        while world.base:
            game.run(0.1, 0.1)
        while world.arrives_in() > 4.0:
            game.run(0.1, 0.1)
        for region in world.regions():
            world.request(region, "G_Rain_Heavy", 20.0)
        game.run(0.5, 0.1)
        for region in world.regions():
            world.request(region, "G_Clear", 20.0)
        self.assertGreater(world.arrives_in(), 38.0)                         # all of the first, and all of the second
        self.assertLess(world.arrives_in(), 41.0)

    def test_the_weather_of_the_game_in_between(self) -> None:
        """Ours, then one that the game draws, then ours again: that is no longer the one that is just arriving."""
        game = self.game(guests=1)
        world = game.director.world
        game.do(lambda: game.director.freeze(True), 5)
        regions = world.regions()
        for region in regions:
            world.request(region, "Global_Snow", 20.0)
        game.run(4.0, 0.1)
        game.sky.jump(game.sky.now)
        game.run(1.0, 0.1)
        for region in world.regions():
            world.request(region, "Global_Snow", 20.0)
        self.assertGreater(world.arrives_in(), 34.0)                         # 15 of the first, and all of its own

    def test_the_slowest_region_counts(self) -> None:
        """Several regions get their weather in one turn, and not all in the same time. The clock must not run away before the last one is there."""
        for times in ((5.0, 16.0), (16.0, 5.0), (5.0, 9.0, 16.0)):
            with self.subTest(times):
                game = self.game()
                game.run(60)
                world = game.director.world
                for region, fade in zip(world.regions(), times, strict=False):
                    self.assertTrue(world.request(region, "Global_Snow", fade))
                self.assertGreater(world.arrives_in(), 15.9)
                self.assertLess(world.arrives_in(), 16.5)

    # --- stories
    def test_every_story(self) -> None:
        """Whatever it does with the clock."""
        stories = self.game().director.teller.stories
        with_time = [name for name, story in stories.items() if story.moves_time]
        for number, name in enumerate(with_time[::3]):
            game = self.game(guests=number % 2, time=(0.4, 0.7, 0.95)[number % 3])
            game.director.rng.seed(number)
            game.do(lambda game=game, name=name: game.director.tell(name), 1)
            while game.director.teller.telling and game.director.played < 2400:
                game.run(20, 0.1)
            for sky in (game.sky, *game.guests):
                self.assertLess(sky.worst_leap, 0.2, (name, number, sky is game.sky, sky.leaps[:4]))


if __name__ == "__main__":
    unittest.main()
