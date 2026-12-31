"""Mistakes that were found by reading the code before a release, each with the play that shows it.   python -I tests/test_review.py"""

import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402


class ReviewTest(unittest.TestCase):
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
        game.run(2)
        return game

    def again(self, **named: Any) -> se.Session:
        """The game is started once more with the settings that were saved."""
        return self.game(saved=dict(se.SAVED), **named)

    def test_switched_off_during_a_combination(self) -> None:
        for look in ("snow_in_summer", "red_night", "frozen_desert", "prison_mist"):
            game = self.game(guests=1)
            game.do(lambda look=look: game.director.choose(look), 5)
            self.assertTrue(game.sky.held)
            game.mod.disable()
            game.run(5)
            self.assertEqual(game.sky.held, set(), look)
            self.assertEqual({zone.base for zone in game.zones}, {se.GRASS, se.SNOW, se.BURN}, look)

    def test_no_colours_are_left_when_a_combination_follows(self) -> None:
        """Noir takes the colours out of the picture. A combination does not state them, so a neutral sky goes first, long enough to be seen."""
        game = self.game()
        game.do(lambda: game.director.choose("noir"), 30)
        begun = game._now
        asked: list[tuple[float, str]] = []
        real = game.sky.ask
        game.sky.ask = lambda base, forecast: (asked.append((game._now - begun, forecast.layer)), real(base, forecast))[1]
        game.do(lambda: game.director.choose("red_night"), 60)
        layers = [layer for _at, layer in asked]
        self.assertIn("WTU_Neutral", layers)
        neutral, combination = (next(at for at, layer in asked if layer == name) for name in ("WTU_Neutral", "Global_BLOODRAIN"))
        self.assertGreater(combination - neutral, 6.0)
        self.assertEqual(game.sky.weather[game.zones[0].base], "Global_BLOODRAIN")
        game.do(lambda: game.director.choose("noir"), 5)
        self.assertEqual(game.sky.weather[game.zones[0].base], "WTU_Noir")

    def test_a_weather_for_ten_minutes_survives_a_restart_although_the_lottery_is_on(self) -> None:
        game = self.game()
        game.settings.lottery_on.value, game.settings.minutes.value = True, 10
        game.run(1.5)
        game.do(lambda: game.director.choose("rain"), 60)
        game.director.save(True)
        game = self.again()
        self.assertEqual((game.director.mode, game.director.look), ("hold", "rain"))
        self.assertEqual(game.director.minutes_left(), 9)
        game.run(600, frame=0.5)
        self.assertEqual(game.director.deciding(), 2, "then the lottery goes on")

    def test_without_continuing_only_the_state_goes(self) -> None:
        game = self.game()
        game.settings.resume.value = False
        game.do(lambda: game.director.choose("rain", "snow"))
        game.do(lambda: game.director.freeze(True))
        game.director.save(True)
        self.assertEqual(se.SAVED["regions"], {"snow": "rain"})
        game = self.again()
        s = game.settings
        self.assertEqual((game.director.mode, s.freeze.value, s.region_looks()), ("free", False, {}))
        self.assertTrue(s.stories_on.value, "whether stories may begin is a wish, not something that was going on")

    def test_regions_only_come_back_when_they_ruled(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("rain", "snow"))
        game.director.save(True)
        self.assertEqual(self.again().director.mode, "hold")
        saved = dict(se.SAVED)
        saved["state"] = {**saved["state"], "held": False}
        game = self.game(saved=saved)
        self.assertEqual((game.director.mode, game.settings.region_looks()), ("free", {}))

    def test_every_change_is_told_when_nobody_is_asked(self) -> None:
        game = self.game()
        game.settings.stories_on.value = game.settings.ask_first.value = False
        d, s = game.director, game.settings
        for prepare, question, wants in (
                (lambda: d.freeze(True), lambda: d.rules.clock("speed"), "say.running"),
                (lambda: d.set_skip("night"), lambda: d.rules.clock("real"), None),
                (lambda: s.put(s.lottery_on, True), lambda: d.rules.tickets({}), None)):
            game.do(prepare)
            told: list[str] = []
            d.notice = told.append
            asked = question()
            self.assertTrue(asked.changes)
            game.do(lambda asked=asked: d.wish(asked), 0.5)
            self.assertEqual(len(told), 1, "one message, not one over the other")
            for change in asked.changes:
                self.assertIn(change.text, told[0], wants)
            d.freeze(False)
            d.set_clock("game")

    def test_frozen_time_can_be_set_whatever_the_clock_would_do(self) -> None:
        """Frozen time goes before every clock, so nothing has to give way."""
        game = self.game()
        d = game.director
        d.set_clock("real")
        d.set_skip("none")
        game.do(lambda: d.freeze(True))
        question = d.rules.time(3.0)
        self.assertEqual(question.changes, [])
        game.do(lambda: d.wish(question), 3)
        self.assertAlmostEqual(d.hour, 3.0, delta=0.05)

    def test_the_menu_follows_the_language(self) -> None:
        game = self.game()
        self.assertEqual(game.settings.messages.display_name, "Messages on the screen")
        game.press("F2")
        game.run(0.5)
        game.click("tab.settings")
        game.click("Deutsch")
        game.run(0.5)
        self.assertEqual(game.settings.messages.display_name, "Meldungen auf dem Bildschirm")


if __name__ == "__main__":
    unittest.main()
