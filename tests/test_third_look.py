"""Mistakes that a second reader found before 0.14.0, who knew nothing of what the first one had found meanwhile. What both had found stands
in test_together.py.

    python -I tests/test_third_look.py
"""

import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402


class ThirdLookTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, stories: bool = False, **named: Any) -> se.Session:
        game = se.Session(self.tmp, **{"time": 0.4, **named})
        game.settings.stories_on.value = stories
        game.run(2)
        return game

    def window(self, page: str, **named: Any) -> se.Session:
        game = self.game(**named)
        game.press("F2")
        game.run(0.5)
        game.click("tab." + page)
        game.run(0.5)
        return game

    @staticmethod
    def texts(game: se.Session) -> str:
        return " ".join(w.Text for shown in game.widgets if shown.in_view for w in shown.all_children() if w.Text)

    @staticmethod
    def lit(game: se.Session, *keys: str) -> list[str]:
        """Which of these buttons are lit."""
        names = {game.word(key): key for key in keys}
        return [names[b.label] for b in game.package.window.buttons if b.fill == game.part("pages").AMBER and b.label in names]

    @staticmethod
    def dark(sky: se.Sky) -> float:
        return abs((sky.light.seen[0] - sky.shown[0] + 0.5) % 1.0 - 0.5) * 1440

    # --- colours that stay
    def asked(self, game: se.Session, *acts: tuple[Any, float]) -> list[tuple[float, str]]:
        """What is asked for in the grassland, and when."""
        found, begun, real = [], game._now, game.sky.ask

        def ask(base: str, forecast: Any) -> None:
            if base == se.GRASS:
                found.append((round(game._now - begun, 1), forecast.layer, forecast.MaxDuration))
            real(base, forecast)

        game.sky.ask = ask
        for act, seconds in acts:
            game.do(lambda act=act: act(game.director), seconds)
        return found

    def test_the_neutral_weather_gets_its_seven_seconds(self) -> None:
        """After Noir a neutral weather sets the colours back. Another wish, or a jump of the clock, must not throw it out half way."""
        for name, act in (("rain", lambda d: d.choose("rain")), ("free", lambda d: d.free()), ("jump", lambda d: d.set_hour(20.0)), ("twice", lambda d: (d.set_hour(20.0), d.choose("rain")))):
            game = self.game()
            asked = self.asked(game, (lambda d: d.choose("noir"), 30), (lambda d: d.choose("clear"), 2), (act, 1), (lambda d: None, 20))
            last = max(when for when, layer, stay in asked if layer == "WTU_Neutral" and not stay)
            after = min(when for when, layer, _stay in asked if layer not in ("WTU_Noir", "WTU_Neutral") or _stay)
            self.assertGreaterEqual(after - last, 6.9, (name, asked))

    def test_a_friend_who_comes_does_not_begin_it_anew(self) -> None:
        game = self.game()
        asked = self.asked(game, (lambda d: d.choose("noir"), 30))
        game.join()
        game.run(9)
        game.do(lambda: game.director.choose("rain"), 25)
        self.assertEqual([layer for _when, layer, _stay in asked].count("WTU_Neutral"), 1, asked)

    def test_the_game_ends_the_neutral_weather_when_the_mod_goes(self) -> None:
        game = self.game()
        asked = self.asked(game, (lambda d: d.choose("noir"), 30))
        game.mod.disable()
        self.assertEqual([(layer, stay) for _when, layer, stay in asked[1:]], [("WTU_Neutral", 7.0)])

    # --- regions
    def test_a_region_that_was_not_loaded_is_given_back_later(self) -> None:
        """Its weather has no end of its own: whoever forgets it leaves it there for good."""
        for middle in ("frozen_desert", "", "off and on"):
            game = self.game()
            game.do(lambda: game.director.choose("heavy_rain"), 5)
            snow = next(zone for zone in game.zones if zone.StartLayer == se.SNOW)
            game.zones.remove(snow)
            standins.free(snow)
            game.run(3)
            if middle == "off and on":
                game.mod.disable()
                game.run(2)
                game.mod.enable()
            elif middle:
                game.do(lambda middle=middle: game.director.choose(middle), 20)
            game.do(lambda: game.director.free(), 60)
            game.zones.append(se.Zone("TimeOfDayVolume", game.sky, se.SNOW, (1000.0, 400.0)))
            game.run(60)
            self.assertEqual(game.sky.held, set(), middle)

    def test_switched_off_while_a_region_is_not_loaded(self) -> None:
        """Nobody can tell it anything, and nobody will be there later. But a jump of the clock makes the game draw everywhere, also there."""
        for remove in (False, True):
            game = self.game()
            game.do(lambda: game.director.choose("noir"), 30)
            snow = next(zone for zone in game.zones if zone.StartLayer == se.SNOW)
            game.zones.remove(snow)
            standins.free(snow)
            game.run(3)
            before = game.sky.now
            asked = self.asked(game)
            game.package.take_out() if remove else game.mod.disable()
            self.assertEqual(game.sky.held, set(), remove)
            self.assertAlmostEqual(game.sky.now, before, delta=1e-6)
            self.assertEqual([(layer, stay) for _when, layer, stay in asked], [("WTU_Neutral", 7.0)], "the others go back as always")

    def test_switched_off_while_the_host_has_no_body(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("heavy_rain"), 5)
        game.do(lambda: game.director.freeze(True), 2)
        game.pc.Pawn = None
        game.run(2)
        game.mod.disable()
        self.assertEqual(game.sky.held, set())
        self.assertFalse(game.sky.bTimeOfDayPaused)

    # --- the clock
    def test_the_sun_is_pulled_during_a_scene(self) -> None:
        for frozen in (False, True):
            game = self.game()
            if frozen:
                game.do(lambda: game.director.freeze(True))
            game.sky.bUseCinematicTimeOfDay = True
            game.run(1)
            game.director.drag(22.0)
            game.run(1)
            game.director.drag(None)
            game.run(1)
            game.sky.bUseCinematicTimeOfDay = False
            game.run(5)
            self.assertAlmostEqual(game.director.hour, 22.0, delta=0.1)

    def test_only_freeze(self) -> None:
        """A clock that runs has light that is up to half an hour old, and renews it. One that stands would keep it."""
        for run in (10, 40, 75, 100, 130):
            game = self.game(guests=1)
            game.run(run)
            game.do(lambda game=game: game.director.freeze(True), 8)
            for sky in (game.sky, game.guests[0]):
                self.assertLess(self.dark(sky), 1, run)

    def test_a_frozen_clock_on_a_map_that_begins_at_nearly_the_same_time(self) -> None:
        for start in (0.4, 0.406, 0.394, 0.45):
            game = self.game(guests=1)
            game.do(lambda game=game: game.director.freeze(True), 5)
            game.pc.Pawn = None
            game.run(5)
            friend = se.Sky(se.vanilla_layers(), False, start)
            game.sky = se.Sky(se.vanilla_layers(), True, start)
            game.sky.guests = [friend]
            game.zones = [se.Zone("WorldTimeOfDayActor", game.sky, se.GRASS)]
            game.travel()
            game.run(10)
            for sky in (game.sky, friend):
                self.assertLess(self.dark(sky), 1, start)

    def test_own_speed_zero_is_a_clock_that_stands(self) -> None:
        for speed in (1.0, 0.5, 20.0):
            game = self.game(time=0.5, guests=1)
            s = game.settings
            s.day_speed.value = s.night_speed.value = speed
            game.director.set_clock("speed")
            game.run(130)
            s.day_speed.value = s.night_speed.value = 0
            game.run(8)
            for sky in (game.sky, game.guests[0]):
                self.assertLess(self.dark(sky), 1, speed)

    def test_the_games_own_weather_after_a_jump(self) -> None:
        """The jump makes the game draw a new weather, which takes longer to arrive than the light was looked after."""
        game = self.game()
        game.do(lambda: game.director.freeze(True), 5)
        game.do(lambda: game.director.set_hour(9.0), 60)
        self.assertTrue(game.sky.light_is_right)

    def test_a_combination_within_a_loop(self) -> None:
        """"Sets the clock to 22:00", also when a loop runs that comes past there."""
        game = self.game()
        game.do(lambda: game.director.wish(game.director.rules.loop("evening")), 5)
        question = game.director.rules.weather("haunted_meadow")
        self.assertEqual(question.changes, [])
        game.do(question.answer, 2)
        self.assertAlmostEqual(game.director.hour, 22.0, delta=0.3)
        self.assertEqual(game.settings.clock_mode(), "loop")

    # --- stories
    def test_the_quiet_time_counts_from_the_moment_it_is_set(self) -> None:
        game = self.game()
        s, d = game.settings, game.director
        game.run(1800, 0.5)
        game.do(lambda: d.wish(d.rules.stories(True)), 60)
        self.assertFalse(d.teller.telling, "stories were off for half an hour: no reason to begin in the same second")
        for before, after in ((1, 90), (90, 1)):
            s.quiet.value = before
            game.run(2)
            s.quiet.value = after
            game.run(2)
            wait = (d._story_at - d.played) / 60
            self.assertTrue(0.55 * after <= wait <= 1.45 * after, (before, after, wait))

    # --- the window
    def test_half_a_removal_does_not_wait_behind_a_closed_window(self) -> None:
        game = self.window("settings")
        game.click("remove")
        game.tap("Escape")
        game.run(1)
        game.press("F2")
        game.run(0.5)
        labels = [b.label for b in game.package.window.buttons]
        self.assertIn(game.word("remove"), labels)
        self.assertNotIn(game.word("remove.sure"), labels)

    def test_the_page_follows_a_key(self) -> None:
        game = self.window("time")
        game.click("skip.night")
        self.assertEqual(self.lit(game, "skip.none", "skip.night"), ["skip.night"])
        game.press("Day / night")
        game.run(1)
        self.assertEqual(self.lit(game, "skip.none", "skip.night"), ["skip.none"])
        game = self.window("start")
        game.do(lambda: game.director.freeze(True), 1)
        game.package.window._live["slider"]().value = 21.0
        game.run(2)
        self.assertTrue(any("21:00" in b.label for b in game.package.window.buttons), "the ladder still shows the old time")

    def test_pulling_the_sun_says_what_gave_way(self) -> None:
        """With the questions off "a message says what gave way", and the page shows it."""
        game = self.window("time")
        game.settings.ask_first.value = False
        game.click("skip.night")
        game.package.window._live["slider"]().value = 23.0
        game.run(1)
        self.assertEqual(self.lit(game, "skip.none", "skip.night"), ["skip.none"])
        self.assertIn(game.word("change.skip_off", game.word("skip.night")), self.texts(game))

    def test_a_weather_for_some_minutes_waits_with_the_right_words(self) -> None:
        game = self.game(stories=True)
        game.settings.minutes.value = 10
        game.do(lambda: game.director.choose("rain"), 2)
        self.assertEqual(game.director.rules.waits("stories")[0][0], game.word("wait.weather_timed", "Rain", 10))

    # --- messages
    def test_no_message_that_nobody_takes_away(self) -> None:
        game = self.game()
        game.run(10)
        game.mod.disable()
        game.package.BUTTONS["reset"].on_press(None)
        self.assertEqual(self.texts(game), "")

    def test_the_language_from_the_menu_of_the_sdk(self) -> None:
        game = self.game()
        game.settings.language.value = "Deutsch"
        game.run(2)
        self.assertEqual(game.director.t.language, "de")
        self.assertEqual(game.settings.messages.display_name, game.word("messages"))

    def test_a_guest_gets_an_answer(self) -> None:
        game = self.game()
        game.sky.authority = False
        game.run(10)
        game.press("Freeze time / let it run")
        game.run(0.5)
        self.assertIn(game.word("not_host")[:20], self.texts(game).replace("\n", " "))
        self.assertFalse(game.settings.freeze.value)


if __name__ == "__main__":
    unittest.main()
