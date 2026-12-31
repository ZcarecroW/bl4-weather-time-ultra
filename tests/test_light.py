"""The world gets the light of the sky one sees. Without help of the mod the game leaves it behind (docs/how-it-works.md, "Light").

    python -I tests/test_light.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session import GRASS, Session, Sky, standins  # noqa: E402

NOON, NIGHT = 0.387, 0.86


class Rule(unittest.TestCase):
    """The game alone: the mistake must exist in the simulation, or the tests below prove nothing."""

    def test_a_jump_leaves_the_light_behind(self) -> None:
        sky = Sky({"G_Clear"}, True, NOON)
        sky.weather, sky.picture = {}, {}
        sky.jump(NIGHT)
        for _ in range(40 * 20):                  # forty seconds at 20 frames each
            sky.tick(0.05)
        self.assertGreater(sky.light.rounds, 0)   # the game did renew the light ...
        self.assertAlmostEqual(sky.light.seen[0], NOON, 2)                   # ... with the sky of noon
        self.assertFalse(sky.light_is_right)

    def test_a_clock_that_stands_keeps_the_old_light_for_ever(self) -> None:
        sky = Sky({"G_Clear"}, True, NOON)
        sky.pause(True)
        sky.jump(NIGHT)
        for _ in range(600 * 20):
            sky.tick(0.05)
        self.assertAlmostEqual(sky.light.seen[0], NOON, 2)


class Light(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(self._tmp.cleanup)

    def tearDown(self) -> None:
        self.assertEqual(standins.ERRORS, [])

    def session(self, **named: object) -> Session:
        game = Session(Path(self._tmp.name), **named)
        game.settings.stories_on.value = False
        game.run(3.0)
        return game

    def everybody_right(self, game: Session, when: str) -> None:
        for number, sky in enumerate((game.sky, *game.guests)):
            self.assertTrue(sky.light_is_right, (when, f"guest {number}" if number else "host", sky.light.seen, sky.shown))

    def test_from_day_to_night_and_back(self) -> None:
        for frozen in (False, True):
            game = self.session(guests=2)
            game.settings.freeze.value = frozen
            game.run(1.0)
            for hour in (23.0, 12.0, 2.0, 6.5, 20.1):
                game.do(lambda hour=hour: game.director.set_hour(hour), 0.1)
                game.run(30.0)                    # the weather that the jump has drawn is over too
                self.everybody_right(game, f"{hour} o'clock, frozen: {frozen}")

    def test_soon(self) -> None:
        """Not after half a minute: two rounds of light, plus the wish itself."""
        game = self.session(guests=1)
        game.do(lambda: game.director.set_hour(23.0), 0.1)
        game.run(3.0)
        for sky in (game.sky, game.guests[0]):
            self.assertAlmostEqual(sky.light.seen[0], sky.now, 2)

    def test_the_sun_on_the_mouse(self) -> None:
        for frozen in (False, True):
            game = self.session(guests=1)
            game.settings.freeze.value = frozen
            game.run(1.0)
            for step in range(12):                # from noon to midnight in a second
                game.director.drag(12.0 + step)
                game.run(0.1)
            game.director.drag(None)
            game.run(6.0)
            self.everybody_right(game, f"frozen: {frozen}")

    def test_a_storm_darkens_the_world(self) -> None:
        for frozen in (False, True):
            game = self.session(guests=1)
            game.settings.freeze.value = frozen
            game.run(12.0)                        # until the friend has got everything once more
            game.do(lambda: game.director.choose("heavy_rain"))
            for _ in range(5):                    # and while it comes up, not only when it is there
                game.run(3.0)
                lit, seen = (next(float(part.split()[-1]) for base, *parts in look[1] if base == GRASS for part in parts if "G_Rain_Heavy" in part)
                             for look in (game.sky.light.seen, game.sky.shown))
                self.assertLess(abs(lit - seen), 0.18)
            game.run(15.0)
            game.arrive()
            self.assertEqual(game.sky.picture[GRASS], "G_Rain_Heavy")
            self.assertTrue(game.sky.light_is_right, frozen)
            if frozen:                            # with a running clock a guest's light follows as slowly as in the game without the mod
                self.assertTrue(game.guests[0].light_is_right)
            game.do(game.director.free)
            game.arrive()
            game.run(4.0)
            self.assertTrue(game.sky.light_is_right, frozen)

    def test_again_and_again_in_a_frozen_night(self) -> None:
        """A guest's light needs a time that is lower than the last one. It may not climb back in between, and not run away."""
        game = self.session(guests=1)
        game.do(lambda: game.director.set_hour(23.0))
        game.do(game.director.toggle_freeze)
        stood = game.sky.now
        for look in ("rain", "clear", "foggy", "heavy_rain") * 3:
            game.do(lambda look=look: game.director.choose(look))
            game.run(30.0)
            self.everybody_right(game, look)
        self.assertLess(abs(game.sky.now - stood), 1.0 / 1440.0)

    def test_a_fast_clock(self) -> None:
        game = self.session(guests=1)
        options = game.settings
        options.clock.value, options.day_speed.value, options.night_speed.value = "Own speed", 60.0, 60.0
        game.run(20.0)
        self.assertLess(abs(game.sky.light.seen[0] - game.sky.now), 0.03)

    def test_the_graphics_card_gets_little_to_do(self) -> None:
        """A round of light costs it something, so it is asked for as often as one can see it and not more. 60 frames a second would make
        211 rounds a minute if it never ended; Unreal does that by default."""
        for prepare, most in ((lambda game: game.director.set_loop(8.0, 17.0, 1.0), 12), (lambda game: game.director.set_clock("real"), 3),
                              (lambda game: game.director.choose("rain"), 35)):
            game = self.session()
            game.settings.fade.value = 120        # the longest there is
            game.do(lambda prepare=prepare, game=game: prepare(game), 5)
            if most < 35:                         # after a jump the light also follows the weather that the game has drawn then, and looks after it for a while
                game.run(85.0)
            rounds = game.sky.light.rounds
            game.run(60.0, 1 / 60)
            self.assertLessEqual(game.sky.light.rounds - rounds, most)
            self.assertLess(abs(game.sky.light.seen[0] - game.sky.now), 5 / 1440)

    def test_a_jump_is_cheap_too(self) -> None:
        game = self.session()
        game.do(game.director.toggle_freeze, 20)
        rounds = game.sky.light.rounds
        game.do(lambda: game.director.set_hour(23.0), 1 / 60)
        game.run(120.0, 1 / 60)
        self.assertLess(game.sky.light.rounds - rounds, 40)

    def test_a_slow_clock_that_stops(self) -> None:
        for frozen in (False, True):
            game = self.session(guests=1)
            game.director.set_loop(8.0, 17.0, 2.0)
            game.run(40.0)
            game.director.freeze(True) if frozen else game.director.set_clock("game")
            game.run(6.0)
            self.assertLess(abs(game.sky.light.seen[0] - game.sky.now), 2 / 1440, frozen)

    def test_it_ends(self) -> None:
        """No light on demand when nothing changes: that is what the game saves its time with."""
        game = self.session()
        game.do(lambda: game.director.set_hour(23.0))
        game.do(game.director.toggle_freeze)
        game.run(50.0)
        rounds = game.sky.light.rounds
        game.run(50.0)                            # now and then for a while longer, if something took longer than the mod has counted
        self.assertLess(game.sky.light.rounds, rounds + 12)
        rounds = game.sky.light.rounds
        game.run(60.0)
        self.assertEqual(game.sky.light.rounds, rounds)

    def test_only_a_weather_is_looked_after(self) -> None:
        """A weather can take longer than the mod has counted. A clock that is set, or turns round, cannot: no light on demand for that."""
        game = self.session()
        game.run(100.0)
        world, found = game.director.world, []
        for change in (lambda: world._sky_changes(0.0), lambda: world.request(world.regions()[0], "G_Rain_Light", 5.0)):
            game.do(change, 12.0)
            rounds = game.sky.light.rounds
            game.run(60.0)
            found.append(game.sky.light.rounds - rounds)
        self.assertLessEqual(found[0], 1)
        self.assertTrue(4 <= found[1] <= 10, found)

    def test_the_mod_goes(self) -> None:
        game = self.session(guests=1)
        game.do(lambda: game.director.set_hour(23.0))
        game.run(5.0)
        game.package.take_out()
        game.run(11.0)
        self.assertAlmostEqual(game.sky.light.seen[0], game.sky.now, 2)


if __name__ == "__main__":
    unittest.main()
