"""The parts together: the mod beside the pause, the photo mode and the cutscenes of the game, and wishes that follow each other quickly.
Each of these went wrong before 0.14.0.

    python -I tests/test_together.py
"""

import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402


class TogetherTest(unittest.TestCase):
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

    def at(self, sky: se.Sky, hour: float, minutes: float = 3.0) -> None:
        """The sky shows this hour."""
        wanted = self.fraction(hour)
        self.assertLess(abs((sky.now - wanted + 0.5) % 1.0 - 0.5) * 1440, minutes, f"{sky.now} is not {hour}:00 ({wanted})")

    @staticmethod
    def fraction(hour: float) -> float:
        return standins.CURRENT.game.part("daytime").fraction_of(hour)

    @staticmethod
    def dark(sky: se.Sky) -> float:
        """Minutes of the game's day between the sky and the light on the world."""
        return abs((sky.light.seen[0] - sky.shown[0] + 0.5) % 1.0 - 0.5) * 1440

    # --- the game is paused, or stutters
    def test_the_light_comes_after_a_pause(self) -> None:
        """Make it night and press Escape at once: the seconds of the pause must not count, or the world stays as bright as at noon."""
        for turns in (True, False):
            for frozen in (False, True):
                for soon in (0.1, 0.4, 1.0):
                    game = self.game(time=0.387)
                    if frozen:
                        game.do(lambda game=game: game.director.freeze(True))
                    game.do(lambda game=game: game.director.set_hour(0.0), soon)
                    game.pause(60, turns=turns)
                    game.run(4)
                    self.assertLess(self.dark(game.sky), 4, (turns, frozen, soon))

    def test_the_light_comes_when_the_game_stutters(self) -> None:
        """The light needs frames, not seconds."""
        game = self.game(time=0.387)
        game.do(lambda: game.director.freeze(True))
        game.do(lambda: game.director.set_hour(0.0), 0.1)
        for _ in range(4):
            game.hitch(1.0)
        game.run(4)
        self.assertLess(self.dark(game.sky), 4)

    def test_a_storm_that_comes_up_during_a_pause(self) -> None:
        for turns in (True, False):
            game = self.game()
            game.do(lambda game=game: game.director.freeze(True))
            game.do(lambda game=game: game.director.choose("heavy_rain"), 2)
            game.pause(120, turns=turns)
            game.run(30)
            self.assertEqual(game.sky.light.seen[1], game.sky.shown[1], turns)

    def test_nothing_runs_on_during_a_pause(self) -> None:
        """Ten minutes in the backpack: the sun does not race on behind it, and "keep my weather" does not run out."""
        clocks = {"speed": lambda d: d.set_clock("speed"), "loop": lambda d: d.set_loop(6.0, 20.0, 30.0), "game": lambda d: None}
        for turns in (True, False):
            for name, clock in clocks.items():
                game = self.game()
                game.settings.day_speed.value = 8.0
                game.do(lambda game=game, clock=clock: clock(game.director), 1)
                game.do(lambda game=game: game.director.choose("rain"), 3)
                game.do(lambda game=game: game.director.keep_for(1.0), 1)
                before, natural = game.sky.now, game.director.natural
                game.pause(600, 0.1, turns)
                self.assertLess(abs(game.sky.now - before) * se.DAY, 0.3 * 30, (name, turns))
                game.run(1)
                self.assertLess(abs((game.sky.now - before + 0.5) % 1.0 - 0.5) * se.DAY, 30 * 1.7, (name, turns))
                self.assertLess((game.director.natural - natural) % 1.0 * se.DAY, 2, (name, turns))
                self.assertEqual(game.director.look, "rain", (name, turns))

    def test_no_weather_is_given_up_because_of_a_pause(self) -> None:
        """The game's list of weathers stands while it is paused. Who asks for a weather then must not think the game does not
        know it."""
        for wait in (0.02, 0.5, 3.0):
            game = self.game()
            s, director = game.settings, game.director
            s.tickets.value, s.lottery_from.value, s.lottery_to.value = {"rain": 1, "foggy": 1}, 1, 1
            game.do(lambda director=director: director.wish(director.rules.lottery(True)), 2)
            left = (director.lottery.until - director.played) + wait
            game.run(max(left - 1.0, 0.1))
            game.pause(300, 0.1)
            game.run(20)
            self.assertEqual(director.keeper.refused, set(), wait)
            game.do(lambda director=director: director.choose("rain"), 0.02)
            game.pause(60)
            game.run(20)
            self.assertEqual(director.keeper.refused, set(), wait)
            self.assertEqual(game.sky.weather[se.GRASS], "G_Rain_Medium")

    def test_a_story_waits_too(self) -> None:
        game = self.game()
        game.do(lambda: game.director.tell(next(iter(game.director.teller.stories))), 2)
        teller = game.director.teller
        before = teller.beat, teller.look, round(teller.left(game.director.told))
        game.pause(900, 0.1)
        self.assertEqual((teller.beat, teller.look), before[:2])
        self.assertAlmostEqual(teller.left(game.director.told), before[2], delta=2)

    def test_the_very_first_jump_brings_a_friend_his_light(self) -> None:
        """"The day goes on" jumps in the first moment of a session: also then the clock rests for the friends who are already there."""
        for start, stood in ((0.40, 0.70), (0.40, 0.42), (0.80, 0.95)):
            game = se.Session(self.tmp, time=start, guests=1, saved={"state": {"time": stood}, "Weather stories": False})
            game.run(6)
            self.assertLess(self.dark(game.guests[0]), 4, (start, stood))

    def test_the_first_jump_on_another_map(self) -> None:
        game = self.game(time=0.55, guests=1)
        game.pc.Pawn = None                       # a loading screen: the mod does nothing for a while
        game.run(20)
        sky, friend = se.Sky(se.vanilla_layers(), True, 0.06), se.Sky(se.vanilla_layers(), False, 0.06)
        sky.guests = [friend]
        game.director._last_time = 0.6
        game.travel()
        game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS)]
        game.do(lambda: game.director.set_hour(0.0), 6)
        for seen in (sky, friend):
            self.assertLess(self.dark(seen), 4)

    def test_a_hair_further_while_the_friends_light_is_on_its_way(self) -> None:
        """Make it night, then pull the sun by a minute or tap "forward": less than the light minds, but it was not there yet."""
        for frozen in (True, False):
            for wait in (0.2, 1.0, 2.5):
                for hours in (0.015, -0.015):
                    game = self.game(time=0.387, guests=1)
                    if frozen:
                        game.do(lambda game=game: game.director.freeze(True))
                    game.do(lambda game=game: game.director.set_hour(0.5), wait)
                    game.director.drag(0.5 + hours)
                    game.run(0.3)
                    game.director.drag(None)
                    game.run(6)
                    for sky in (game.sky, game.guests[0]):
                        self.assertLess(self.dark(sky), 4, (frozen, wait, hours))

    def test_time_stops_soon_after_a_friend_has_come(self) -> None:
        """While the clock runs, his game puts the light right after 70 seconds. If the clock is stopped before that, nobody would."""
        ways = {"freeze": lambda d: d.freeze(True), "slow": lambda d: (setattr(self.settings.day_speed, "value", 0.1), setattr(self.settings.night_speed, "value", 0.1), d.set_clock("speed")),
                "loop": lambda d: d.set_loop(10.0, 16.0, 0.5), "a little later": lambda d: (d.freeze(True), d.set_hour(d.hour + 0.1))}
        for name, way in ways.items():
            for wait in (1, 8, 20, 60):
                game = self.game(time=0.387)
                self.settings = game.settings
                friend = game.join()
                game.run(wait)
                game.do(lambda way=way: way(game.director), 20)
                self.assertLess(self.dark(friend), 17, (name, wait))
                self.assertLess(self.dark(game.sky), 17, (name, wait))

    def test_one_click_on_the_time_bar(self) -> None:
        """The sun goes from evening to noon in a single step of the hand. That is no slow walk, although nothing had moved for a while."""
        for frozen in (True, False):
            for start, hour in ((0.8337, 14.0), (0.8337, 23.5), (0.387, 0.5), (0.387, 9.0)):
                game = self.game(time=start, guests=1)
                if frozen:
                    game.do(lambda game=game: game.director.freeze(True), 5)
                game.press("F2")
                game.run(1)
                game.package.window._live["slider"]().value = hour
                game.run(6)
                self.at(game.sky, hour, 4)
                for sky in (game.sky, game.guests[0]):
                    self.assertLess(self.dark(sky), 5, (frozen, start, hour))

    def test_a_friend_comes_during_a_slow_loop(self) -> None:
        for speed in (0.1, 0.5, 1.0, 2.0, 5.0):
            game = self.game(time=0.4)
            game.do(lambda game=game, speed=speed: game.director.set_loop(10.0, 20.0, speed), 30)
            friend = game.join()
            game.run(45)
            self.assertLess(self.dark(friend), 31, speed)

    # --- the photo mode
    def test_the_slider_of_the_photo_mode_works(self) -> None:
        """Whatever holds the clock lets it go as long as somebody takes a photo, and has it back afterwards."""
        ways = {
            "frozen": lambda d: d.freeze(True),
            "loop": lambda d: d.wish(d.rules.loop("sunset")),
            "real": lambda d: d.wish(d.rules.clock("real")),
            "no night": lambda d: d.wish(d.rules.skip("night")),
            "speed": lambda d: (d.set_clock("speed"), setattr(self.settings.day_speed, "value", 30.0)),
            "game": lambda d: None,
        }
        for alone in (True, False):
            for name, way in ways.items():
                game = self.game(time=0.387, guests=0 if alone else 1)
                self.settings = game.settings
                game.do(lambda way=way: way(game.director), 5)
                before = game.sky.now
                game.photo_mode()
                step = game.photo_frames if alone else game.run
                step(1.5)
                game.photo_time(23.0)
                step(6)
                self.assertLess(abs(game.sky.now - 23.0 / 24.0) * 1440, 3, (name, alone))
                if alone:                         # the number in the actor stands meanwhile: the game itself asks for nothing
                    self.assertLess(self.dark(game.sky), 4, (name, alone))
                game.photo_ends()
                game.run(1.2)
                if name not in ("speed",):
                    self.assertLess(abs((game.sky.now - before + 0.5) % 1.0 - 0.5) * 1440, 20, (name, alone))
                game.run(5)
                self.assertLess(self.dark(game.sky), 16, (name, alone))

    def test_nothing_changes_while_one_takes_a_photo(self) -> None:
        """Story, lottery and "keep my weather" wait, or the sky would be another one before the button is pressed."""
        game = self.game()
        s, director = game.settings, game.director
        s.lottery_from.value = s.lottery_to.value = 1
        game.do(lambda: director.wish(director.rules.lottery(True)), 5)
        drawn, shown = director.lottery.current, dict(game.sky.weather)
        self.assertTrue(drawn)
        game.photo_mode()
        game.photo_frames(300)
        self.assertEqual((director.lottery.current, dict(game.sky.weather)), (drawn, shown))
        game.photo_ends()
        game.run(70)
        self.assertNotEqual(director.lottery.current, drawn)

    def test_a_photo_leaves_no_wrong_time_behind(self) -> None:
        """What is saved for the next start is the time of the world, not that of the photo."""
        game = self.game(guests=1)
        game.photo_mode()
        game.run(1.5)
        game.photo_time(23.0)
        game.run(200)
        game.director.save(True)
        self.assertLess(abs(se.SAVED["state"]["time"] - 0.4) * 1440, 10)

    def test_stories_follow_the_clock_only_when_they_should(self) -> None:
        for follows, speed, wanted in ((False, 4.0, 1.0), (True, 4.0, 4.0), (True, 60.0, 4.0), (True, 0.5, 0.5), (True, 0.0, 0.25)):
            game = self.game()
            s = game.settings
            s.story_clock.value, s.day_speed.value, s.night_speed.value = follows, speed, speed
            game.do(lambda game=game: game.director.set_clock("speed"), 2)
            told, played = game.director.told, game.director.played
            game.run(20)
            self.assertAlmostEqual((game.director.told - told) / (game.director.played - played), wanted, delta=0.02, msg=(follows, speed))
            game.do(lambda game=game: game.director.freeze(True), 1)
            self.assertEqual(game.director.story_pace, 1.0, "a frozen clock does not stop the stories")

    # --- wishes during a cutscene
    def test_wishes_in_a_cutscene_follow_each_other(self) -> None:
        """Noon, then freeze: both count when the scene is over."""
        game = self.game(time=0.1)
        game.sky.bUseCinematicTimeOfDay = True
        game.run(1)
        game.do(lambda: game.director.set_hour(0.0))
        game.do(lambda: game.director.freeze(True))
        game.sky.bUseCinematicTimeOfDay = False
        game.run(5)
        self.at(game.sky, 0.0)

    def test_day_and_night_twice_in_a_cutscene(self) -> None:
        game = self.game(time=self.noon)
        game.sky.bUseCinematicTimeOfDay = True
        game.run(1)
        for _ in range(2):
            game.do(lambda: game.director.wish(game.director.rules.time(game.director.other_half())))
        game.sky.bUseCinematicTimeOfDay = False
        game.run(5)
        self.at(game.sky, 8.0)

    noon = 2607.0 / se.DAY

    def test_a_wish_goes_before_the_day_goes_on(self) -> None:
        """A map that opens with a scene: the time that was asked for meanwhile counts, not the one from yesterday."""
        saved = {"state": {"time": 0.55, "held": False}}
        game = se.Session(self.tmp, time=0.40, saved=saved)
        game.settings.stories_on.value = False
        game.sky.bUseCinematicTimeOfDay = True
        game.run(2)
        game.do(lambda: game.director.set_hour(0.0))
        game.sky.bUseCinematicTimeOfDay = False
        game.run(3)
        self.at(game.sky, 0.0)

    # --- off and on, and gone
    def test_the_time_without_the_mod_after_a_break(self) -> None:
        """Switched off for a while and on again, then the first touch of the clock: the break must not be counted twice."""
        game = self.game(time=0.1)
        game.mod.disable()
        game.run(120)
        game.mod.enable()
        game.run(120)
        without = game.sky.now
        game.do(lambda: game.director.set_hour(0.0), 10)
        game.package.take_out()
        game.run(1)
        self.assertAlmostEqual((game.sky.now - without) % 1.0 * se.DAY, 11, delta=5)

    def test_the_last_words_stay(self) -> None:
        """They name the file that has to be deleted by hand: a key pressed now must not take them away."""
        game = self.game()
        game.package.take_out()
        shown = [w for w in game.widgets if w.in_view]
        self.assertTrue(shown)
        game.press("F2")
        game.run(1)
        self.assertEqual([w for w in game.widgets if w.in_view], shown)

    # --- what the texts promise
    def test_a_favourite_is_what_one_sees(self) -> None:
        game = self.game()
        director, s = game.director, game.settings
        game.do(lambda: director.choose("rain"), 3)
        game.do(lambda: director.tell("sunstorm" if "sunstorm" in director.teller.stories else next(iter(director.teller.stories))), 1)
        director.teller.look = "aurora"
        game.do(lambda: director.keep_favourite(0), 1)
        self.assertEqual(s.favourite(0), "aurora")
        game.do(director.drop_story, 1)
        game.do(lambda: director.keep_favourite(1), 1)
        self.assertEqual(s.favourite(1), "rain")

    def test_a_favourite_from_a_region_from_a_mood_and_from_the_game(self) -> None:
        game = self.game()
        director, s = game.director, game.settings
        game.do(lambda: director.choose("snow", "grass"), 3)
        game.do(lambda: director.keep_favourite(0), 1)
        self.assertEqual(s.favourite(0), "snow")
        game.do(director.free, 1)
        game.do(lambda: director.tell(next(iter(director.teller.stories))), 1)
        director.teller.look = "fall3"
        game.run(3)
        game.do(lambda: director.keep_favourite(1), 1)
        self.assertEqual(s.favourite(1), "heavy_rain")
        game.do(director.free, 4)
        game.sky._show(se.GRASS, "G_Foggy")
        game.do(lambda: director.keep_favourite(2), 1)
        self.assertEqual(s.favourite(2), "foggy")

    def test_a_favourite_from_a_dlc_map(self) -> None:
        game = self.game(sky="ToD_Harp_P")
        game.sky._show("Own_Cycle", "H_Clear")
        game.do(lambda: game.director.keep_favourite(3), 1)
        self.assertEqual(game.settings.favourite(3), "clear")

    def test_the_playlist_goes_on_after_a_restart(self) -> None:
        game = self.game()
        s, director = game.settings, game.director
        s.tickets.value, s.lottery_order.value = {"rain": 1, "foggy": 1, "clear": 1}, True
        s.lottery_from.value = s.lottery_to.value = 5
        game.do(lambda: director.wish(director.rules.lottery(True)), 5)
        game.run(310)
        self.assertEqual(director.lottery.current, "foggy")
        director.save(True)
        saved = dict(se.SAVED)
        left = director.lottery_left()
        again = se.Session(self.tmp, saved=saved)
        again.settings.stories_on.value = False
        again.run(3)
        self.assertEqual(again.director.lottery.current, "foggy")
        self.assertLessEqual(abs(again.director.lottery_left() - left), 1)
        again.run(310)
        self.assertEqual(again.director.lottery.current, "clear")

    def test_a_damaged_draw_is_forgotten(self) -> None:
        for drawn in (["rain"], ["nothing", 3], ["rain", "x"], "rain", 5, [None, None], {"rain": 1}, ["rain", float("nan")], ["aurora", 3]):
            saved = {"state": {"held": False, "drawn": drawn}, "Weather lottery": True, "lottery_tickets": {"foggy": 1}, "Weather stories": False}
            game = se.Session(self.tmp, saved=saved)
            game.run(3)
            self.assertEqual(game.director.lottery.current, "foggy", drawn)


if __name__ == "__main__":
    unittest.main()
