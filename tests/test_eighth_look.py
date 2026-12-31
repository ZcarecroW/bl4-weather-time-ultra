"""0.18.1: half the questions, a third less Python, no file written in the middle of play, limits for what a host sends.   python -I tests/test_eighth_look.py"""

import random
import sys
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402
import surface  # noqa: E402
from test_seventh_look import FRAME, Look  # noqa: E402


class EighthLook(Look):
    def snowy(self) -> se.Session:
        """A calm meadow, on which "Whiteout" brings snow and not, as the world logic wants it, a downpour."""
        game = self.game()
        game.settings.world_logic.value = False
        game.run(60)
        return game

    # --- the settings file: writing it takes ten times longer than the longest turn, so it waits for a moment nobody notices
    def saves(self, game: se.Session) -> list[float]:
        """The moments at which the file is written, from now on."""
        found, plain = [], game.mod.save_settings

        def save() -> None:
            found.append(game._now)
            plain()
        game.mod.save_settings = save
        return found

    def test_no_file_is_written_in_the_middle_of_play(self) -> None:
        game = se.Session(self.tmp, guests=1, time=0.3)                      # with friends there is no pause
        game.run(5)
        begun, found = game._now, self.saves(game)
        game.run(2400, 0.1)
        self.assertLessEqual(len(found), 4, "stories go on all the time, and that is worth a line, but not every minute")
        self.assertGreaterEqual(len(found), 3, "a crash shall not take more than ten minutes along")
        self.assertGreater(found[0] - begun, 500)

    def test_what_the_player_does_is_written_soon(self) -> None:
        game = se.Session(self.tmp, guests=1, time=0.3)
        game.run(70)
        found, begun = self.saves(game), game._now
        game.do(lambda: game.director.choose("aurora"), 0.0)
        game.run(61, 0.1)
        self.assertTrue(found)
        self.assertLessEqual(found[-1] - begun, 61)
        self.assertEqual(se.SAVED["state"]["look"], "aurora")

    def test_a_pause_is_a_good_moment(self) -> None:
        game = se.Session(self.tmp, time=0.3)
        game.run(200, 0.1)
        found = self.saves(game)
        game.run(30, 0.1)
        self.assertEqual(found, [])
        game.pause(1.0)
        self.assertEqual(len(found), 1)
        game.pause(30.0)
        self.assertEqual(len(found), 1, "nothing changes in a pause")

    def test_whoever_leaves_loses_nothing(self) -> None:
        game = se.Session(self.tmp, guests=1, time=0.3)
        game.run(100, 0.1)
        game.pc.Pawn = None
        game.run(1.5)
        story, left = game.director.teller.story, se.SAVED["state"]["story"]
        self.assertEqual(left.get("story"), story.name if story is not None else None)
        self.assertAlmostEqual(se.SAVED["state"]["time"], game.sky.now, delta=0.001)

    # --- the network: on a friend's PC the host decides what stands in the lists
    def test_a_host_who_sends_endless_lists(self) -> None:
        game = se.Session(self.tmp, sky="ToD_Prison_P", time=0.3)
        game.run(3)
        game.sky.authority = False
        reads = [0]

        class Entry:
            @property
            def ZoneId(self) -> str:
                reads[0] += 1
                return f"zone {reads[0]}"
            BaseLayerOverride = "Any_Default_Cycle"

        class Endless(list):
            def __iter__(self) -> Any:
                raise AssertionError("whoever walks through a list of the network without a limit")
        with unittest.mock.patch.object(type(game.zones[0]), "WorldBaseLayerOverrides", Endless(Entry() for _ in range(2048))):
            game.run(1.5)
            self.assertTrue(game.director.world.watches)
            self.assertGreater(reads[0], 0)
            self.assertLess(reads[0], 200, "64 in each look")
        self.assertLessEqual(len(game.director.world._swapped), 64)

    # --- the ground: nothing is worked out while nothing changes
    def test_the_short_way_says_the_same_as_the_long_one(self) -> None:
        """Skies that change, stand and turn back at random: one cover may rest, the other one works everything out each time."""
        se.Session(self.tmp)                      # loads the mod
        cover = sys.modules["weather_time_ultra.cover"]
        rested = 0
        for seed in range(150):
            rng = random.Random(seed)
            short, long, last = cover.Cover(), cover.Cover(), None
            types, home, settles = [rng.choice((0.0, 0.5, 1.0)) for _ in range(5)], rng.choice((None, *cover.KINDS)), rng.choice((5.0, 45.0, 180.0))
            goal, speed = list(types), 1.0
            for turn in range(400):
                if rng.random() < 0.02:
                    goal, speed = [rng.choice((-0.5, 0.0, 0.25, 0.5, 0.75, 0.76, 1.0)) for _ in range(5)], rng.choice((0.01, 0.05, 1.0))
                if rng.random() < 0.01:
                    home = rng.choice((None, *cover.KINDS))
                if rng.random() < 0.01:
                    settles = rng.choice((5.0, 45.0, 180.0))
                types = [now + max(-speed, min(speed, there - now)) for now, there in zip(types, goal, strict=True)]
                passed, sky = rng.choice((0.05, 0.1, 0.5)), tuple(types)
                whole = long.step(sky, home, passed, settles)
                if short.rests(sky, home):
                    rested += 1
                else:
                    last = short.step(sky, home, passed, settles)
                self.assertEqual(last, whole, (seed, turn))
                self.assertEqual((short.moves, short.hurries, short.grows, short.foreign), (long.moves, long.hurries, long.grows, long.foreign), (seed, turn))
        self.assertGreater(rested, 10_000)

    def test_a_calm_ground_is_not_worked_out_again(self) -> None:
        game = self.snowy()
        cover, count = game.director.cover, [0]
        plain = cover.step

        def step(*args: Any) -> Any:
            count[0] += 1
            return plain(*args)
        cover.step = step
        game.run(20, 0.05)
        self.assertEqual(count[0], 0)
        game.do(lambda: game.director.choose("whiteout"), 60)
        self.assertGreater(count[0], 100)
        self.assertGreater(cover.settled[2], 0.9, "snow")

    def test_a_ground_that_the_game_did_not_take_is_laid_again(self) -> None:
        game = self.snowy()
        world, plain = game.director.world, game.director.world.lay
        game.do(lambda: game.director.choose("whiteout"), 0.0)
        game.run(17, 0.05)                        # the old cover is drawn away just now
        fails = [0]

        def lay(ground: Any) -> None:
            fails[0] += 1
            raise RuntimeError("the game is busy")
        world.lay = lay
        game.run(300, 0.1)                        # after an error it goes on more slowly. So long that everything has settled, and nothing is left to work out
        self.assertTrue(game.director.cover._still)
        self.assertGreater(fails[0], 5)
        self.assertNotEqual(world.ground, sys.modules["weather_time_ultra.cover"].UNTOUCHED)
        world.lay = plain
        game.run(5, 0.05)
        self.assertEqual(world.ground, sys.modules["weather_time_ultra.cover"].UNTOUCHED)
        self.assertTrue(standins.ERRORS and all("the game is busy" in line for line in standins.ERRORS))
        standins.ERRORS.clear()

    def test_a_body_that_comes_back_while_it_melts(self) -> None:
        """Dead, or in a scene, and back while the snow was on its way out: what was missed is not made up for in one step."""
        for look, lost, back in (("snow", 12.0, 4.0), ("snow", 6.0, 9.0), ("snow", 12.0, 6.0), ("whiteout", 0.5, 13.0), ("heavy_dust", 6.0, 6.0)):
            with self.subTest(look=look, lost=lost, back=back):
                game = se.Session(self.tmp, saved={"Weather stories": False, "World logic": False})
                game.run(1.0)
                game.do(lambda look=look: game.director.choose(look), 0.0)
                game.arrive()
                game.run(70.0, 0.1)
                game.watch = surface.Warden(game)
                game.do(lambda: game.director.choose("clear"), 0.0)
                game.run(lost, 0.1)
                body, game.pc.Pawn = game.pc.Pawn, None
                game.run(back, 0.1)
                game.pc.Pawn = body
                game.run(60.0, 0.1)
                self.assertEqual(game.watch.complaints(), [])

    # --- turns: three frames apart when nothing happens, two while snow comes or goes
    def turns(self, game: se.Session, seconds: float) -> float:
        count, plain = [0], game.package._whole_turn

        def turn(now: float) -> None:
            count[0] += 1
            plain(now)
        with unittest.mock.patch.object(game.package, "_whole_turn", turn):
            game.run(seconds, FRAME)
        return count[0] / seconds

    def test_how_often_the_mod_gets_up(self) -> None:
        game = self.snowy()
        self.assertAlmostEqual(self.turns(game, 5), 20, delta=0.5)
        game.do(lambda: game.director.choose("whiteout"), 1.0)
        self.assertTrue(game.director.hurries)
        self.assertAlmostEqual(self.turns(game, 5), 30, delta=0.5)
        game.run(180)
        self.assertFalse(game.director.hurries)
        self.assertAlmostEqual(self.turns(game, 5), 20, delta=0.5)

    # --- the controller of the player is remembered for a second
    def test_a_new_map_brings_a_new_controller(self) -> None:
        for wait in (0.0, 0.3, 0.6, 0.9):
            game = self.game()
            game.run(wait)
            old = game.pc
            game.travel()
            standins.free(old)                    # the game has thrown it away
            self.assertIsNot(game.pc, old)
            game.held.add("F2")
            game.run(0.15, FRAME)
            game.held.discard("F2")
            game.run(1.5, FRAME)
            game.press("F2") if not game.package.window.is_open else None
            game.run(0.5, FRAME)
            self.assertTrue(game.package.window.is_open, wait)
            self.assertEqual((game.pc.ignored_look, game.pc.ignored_move), (1, 1))
            game.tap("Escape")
            game.run(0.3, FRAME)
            self.assertEqual((game.pc.ignored_look, game.pc.ignored_move), (0, 0))

    def test_without_a_body_nobody_relies_on_the_old_controller(self) -> None:
        """One that the game has given up can live on until its next clean-up."""
        game = self.game()
        world = game.director.world
        self.assertIs(world.player, game.pc)
        game.pc.Pawn = None
        game.run(1.1, 0.05)
        self.assertIsNotNone(world._pc())
        self.assertIsNone(world.player, "then the game is asked who it is")

    # --- the mouse
    def test_a_button_clicked_in_passing(self) -> None:
        """There, clicked, and gone again before its turn has come: nobody has seen the mouse on it. The click counts all the same, half a second later at most."""
        for place in range(12):
            game, window = self.open("stories")
            buttons = [b for b in window.buttons if b.action is not None and b.label.startswith(tuple(game.word("tab." + tab) for tab in ("time", "weather", "lottery")))]
            game.run(place * FRAME, FRAME)
            target = buttons[place % len(buttons)]
            target.widget().checked = True
            game.run(0.55, FRAME)
            self.assertEqual(game.word("tab." + window.tab), target.label)

    def test_only_the_button_below_the_mouse_is_asked_for_a_click(self) -> None:
        game, window = self.open("stories")
        asked: dict[int, int] = {}
        plain = standins.Widget.IsChecked

        def checked(widget: Any) -> bool:
            asked[id(widget)] = asked.get(id(widget), 0) + 1
            return plain(widget)
        lit = game.point(self.button(game, window, "tab.time"))
        with unittest.mock.patch.object(standins.Widget, "IsChecked", checked):
            game.run(0.2, FRAME)
            asked.clear()
            game.run(2.0, FRAME)
        self.assertGreaterEqual(asked.pop(id(lit)), 115, "in every frame")
        self.assertGreater(len(asked), 40, "but nobody is forgotten,")
        self.assertGreaterEqual(min(asked.values()), 3)
        self.assertLessEqual(max(asked.values()), 6, "only seldom asked")


class SecondReader(Look):
    """What somebody found who had not written the code (version 0.18.0). Numbers as in his report."""

    def setUp(self) -> None:
        super().setUp()
        self.patches: list[Any] = []
        self.addCleanup(lambda: [patch.stop() for patch in self.patches])

    def refuse(self, owner: type, name: str, *places: int) -> list[int]:
        """The game refuses these calls of one function, counted from now on. Gives a list with the number of calls."""
        plain, calls = getattr(owner, name), [0]

        def call(this: Any, *args: Any) -> Any:
            calls[0] += 1
            if calls[0] - 1 in places:
                raise RuntimeError("the game refuses")
            return plain(this, *args)
        for old in self.patches:                  # one at a time
            old.stop()
        patch = unittest.mock.patch.object(owner, name, call)
        self.patches[:] = [patch]
        patch.start()
        return calls

    def refused(self) -> None:
        """One line in the log, and no other error."""
        self.assertTrue(standins.ERRORS and all("the game refuses" in line for line in standins.ERRORS), standins.ERRORS)
        standins.ERRORS.clear()

    # --- 1: a loop and a weather
    def test_a_quick_loop_does_not_lose_the_sky(self) -> None:
        """It went on backwards while the sky went forward: 1,226 seconds of the day apart, and ten minutes until they were together again."""
        for speed in (4.0, 60.0):
            game = self.game(guests=1, time=0.8)
            d = game.director
            game.do(lambda speed=speed: d.set_loop(18, 24, speed), 0)
            while d.clock._way > 0:
                game.run(0.1, 0.1)
            game.do(lambda: d.choose("rain"), 0)
            most = 0.0
            for _ in range(900):
                game.run(0.1, 0.1)
                most = max(most, d.world._lead * se.DAY)
            self.assertLess(most, 35, speed)
            self.assertEqual(d.world._lead, 0.0)
            before = game.sky.now
            game.run(20, 0.1)
            self.assertNotAlmostEqual(game.sky.now, before, delta=1e-4, msg="and the loop goes on")

    # --- 2: dusk with a friend
    def test_the_clock_does_not_hang_at_the_border_of_the_night(self) -> None:
        for day, night, begin, end in ((1.0, 0.25, 20.05, 20.5), (0.5, 1.0, 5.2, 5.8)):
            with self.subTest(day=day, night=night):
                game = self.game(guests=1)
                d, s, times = game.director, game.settings, game.part("daytime")
                s.clock.value, s.day_speed.value, s.night_speed.value = "Own speed", day, night
                game.do(lambda begin=begin: d.set_hour(begin), 5)
                starts, rounds = [], game.sky.light.rounds
                with unittest.mock.patch.object(type(game.sky), "pause", lambda sky, on, plain=type(game.sky).pause: (starts.append(on), plain(sky, on))[1]):
                    begun = game._now
                    while times.distance(times.fraction_of(end), game.sky.now) < 0:
                        game.run(1, 0.05)
                        self.assertLess(game._now - begun, 1200)
                self.assertLessEqual(starts.count(False), 2, "it is let go once")
                self.assertLess(game.sky.light.rounds - rounds, 120)

    # --- 3 and 4: the game refuses one call
    def test_a_refused_weather_comes_all_the_same(self) -> None:
        for guests, first, then, layer, place in ((0, "rain", "heavy_rain", "G_Rain_Heavy", 0), (0, "aurora", "sepia", "WTU_Sepia", 0), (1, "rain", "sepia", "WTU_Sepia", 6)):
            with self.subTest(then=then, place=place):
                game = self.game(guests=guests)
                game.settings.fade.value = 5
                game.do(lambda first=first: game.director.choose(first), 0)
                game.arrive()
                self.refuse(se.Zone, "TransitionWeatherLayer", place)
                game.do(lambda then=then: game.director.choose(then), 0)
                game.run(60, 0.1)
                self.assertEqual(game.sky.weather[se.GRASS], layer)
                self.refused()

    def test_a_region_that_refuses_for_long_does_not_stop_the_others(self) -> None:
        game = self.game()
        game.settings.fade.value = 5
        plain, calls = se.Zone.TransitionWeatherLayer, [0]

        def call(zone: Any, forecast: Any) -> None:
            if zone.base == se.SNOW:
                calls[0] += 1
                raise RuntimeError("the game refuses")
            plain(zone, forecast)
        with unittest.mock.patch.object(se.Zone, "TransitionWeatherLayer", call):
            game.do(lambda: game.director.choose("aurora"), 0)
            game.run(60, 0.1)
            self.assertEqual((game.sky.weather[se.GRASS], game.sky.weather[se.BURN]), ("WTU_Aurora", "WTU_Aurora"))
            self.assertLess(calls[0], 70, "once a second, not in every turn")
        game.run(10, 0.1)
        self.assertEqual(game.sky.weather[se.SNOW], "WTU_Aurora")
        self.refused()

    def test_a_refused_sky_comes_all_the_same(self) -> None:
        for way in ("there", "back"):
            with self.subTest(way):
                game = self.game(guests=1)
                game.settings.fade.value = 5
                if way == "there":
                    self.refuse(se.Zone, "TransitionBaseLayer", 1)
                game.do(lambda: game.director.choose("midnight_snow"), 0)
                game.run(40, 0.1)
                self.assertEqual({zone.base for zone in game.zones}, {"Return_From_Elpis"})
                if way == "back":
                    self.refuse(se.Zone, "TransitionBaseLayer", 1)
                    game.do(game.director.free, 0)
                    game.run(40, 0.1)
                    self.assertEqual([zone.base for zone in game.zones], [zone.StartLayer for zone in game.zones])
                self.refused()

    def test_a_click_is_not_lost_when_the_look_at_the_world_fails(self) -> None:
        game = self.game()
        calls = self.refuse(se.Library, "GetAllActorsOfClass", *range(2, 14))
        game.director.wishes.append(lambda: game.director.choose("aurora"))
        game.run(3, FRAME)
        self.assertLess(calls[0], 8, "and nobody asks in every turn")
        game.run(60, 0.1)
        self.assertEqual(game.sky.weather[se.GRASS], "WTU_Aurora")
        self.refused()

    # --- 5: and while the mod is switched off
    def test_everything_goes_back_although_the_game_refuses_once(self) -> None:
        for look in ("sepia", "midnight_snow"):
            for owner, name in ((se.Library, "StartTimeOfDay"), (se.Zone, "TransitionWeatherLayer"), (se.Zone, "TransitionBaseLayer"), (se.Library, "GetAllActorsOfClass")):
                for place in (0, 1, 2):
                    with self.subTest(look=look, name=name, place=place):
                        game = self.game(guests=1)
                        game.settings.fade.value = 5
                        game.do(lambda look=look: game.director.choose(look), 20)
                        game.do(game.director.toggle_freeze, 5)
                        game.arrive()
                        self.refuse(owner, name, place)
                        game.mod.disable()
                        game.run(60, 0.1)
                        self.assertFalse(game.sky.bTimeOfDayPaused or game.guests[0].bTimeOfDayPaused)
                        self.assertEqual(game.sky.held, set())
                        self.assertEqual([zone.base for zone in game.zones], [zone.StartLayer for zone in game.zones])
                        self.assertEqual(game.sky.materials, surface.SHIPPED)
                        self.assertFalse(game.package.aftercare.get_active_count(), "and then nothing of the mod runs any more")
                        standins.ERRORS.clear()

    def test_regions_that_cannot_be_read_are_not_forgotten(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("sepia"), 30)
        plain, calls = type(game.zones[0]).WorldWeatherData, [0]

        def refused(zone: Any) -> Any:
            calls[0] += 1
            if calls[0] == 2:                     # the first look asks whether all regions are loaded, the second one is to give them back
                raise RuntimeError("the game refuses")
            return plain.fget(zone)
        with unittest.mock.patch.object(type(game.zones[0]), "WorldWeatherData", property(refused)):
            game.mod.disable()
            self.assertTrue(game.sky.held)
            game.run(20, 0.1)
        self.assertEqual(game.sky.held, set())
        self.assertFalse(game.package.aftercare.get_active_count())
        self.refused()

    def test_whoever_becomes_a_guest_gives_nothing_back_there(self) -> None:
        """Host with a weather of his own, then in a friend's world: what is noted belongs to the world he has left."""
        game = self.game()
        game.do(lambda: game.director.choose("sepia"), 30)
        self.assertTrue(game.director.keeper.slots)
        game.pc.Pawn = None
        game.run(2, 0.1)
        sky = se.Sky(se.vanilla_layers(), False, 0.4)
        game.travel(authority=False)
        game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS), se.Zone("TimeOfDayVolume", sky, se.GRASS, (0.0, 400.0))]
        game.run(5, 0.1)
        self.assertTrue(game.director.world.watches)
        for name in ("TransitionWeatherLayer", "TransitionBaseLayer"):
            with unittest.mock.patch.object(se.Zone, name, side_effect=AssertionError("a guest has asked for a sky")):
                game.mod.disable()
                game.run(10, 0.1)
                self.assertFalse(game.package.aftercare.get_active_count())
                game.mod.enable()
                game.run(3, 0.1)

    # --- 6: the hour of a combination that is still on its way
    def test_what_the_player_says_later_about_the_clock_counts(self) -> None:
        for wish, there, words in ((lambda d: d.toggle_freeze(), 0.0, "00:00"), (lambda d: d.wish(d.rules.loop("day")), 11.2, ""),
                                   (lambda d: d.wish(d.rules.skip("night")), 11.2, ""), (lambda d: d.wish(d.rules.clock("speed")), 0.0, "")):
            game = self.game(time=0.33)
            d, times, said = game.director, game.part("daytime"), []
            game.do(lambda d=d: d.choose("sepia"), 0)
            game.arrive()
            d.notice = said.append
            game.do(lambda d=d: d.choose("midnight_snow"), 4)
            self.assertAlmostEqual(times.hour_of(game.sky.now), 11.2, delta=0.1)
            game.do(lambda d=d, wish=wish: wish(d), 0)
            game.run(30, 0.1)
            self.assertAlmostEqual((times.hour_of(game.sky.now) - there + 12) % 24, 12, delta=0.3)
            self.assertIn(words, said[-1], "and the message says so")

    def test_an_hour_from_before_the_mod_was_off_is_forgotten(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("sepia"), 0)
        game.arrive()
        game.do(lambda: game.director.choose("midnight_snow"), 2)
        game.mod.disable()
        game.run(1200, 0.25)
        before = game.sky.now
        game.mod.enable()
        game.run(30, 0.1)
        self.assertAlmostEqual(game.sky.now, before + 30 / se.DAY, delta=0.002)

    # --- 7: a double click on something that leads to a question
    def test_the_second_click_of_a_double_click_answers_nothing(self) -> None:
        for how in ("ask.yes", "ask.always"):
            game, window = self.open("time")
            game.do(game.director.toggle_freeze, 0.5)
            game.point(self.button(game, window, "clock.loop")).checked = True
            game.run(0.2, FRAME)
            self.assertIsNotNone(window.question)
            for _ in range(2):
                game.point(self.button(game, window, how)).checked = True
                game.run(0.15, FRAME)
                self.assertIsNotNone(window.question)
            self.assertTrue(game.settings.ask_first.value)
            game.run(0.4, FRAME)
            game.point(self.button(game, window, how)).checked = True        # read, and meant
            game.run(0.2, FRAME)
            self.assertIsNone(window.question)
            self.assertEqual((game.settings.clock_mode(), game.settings.freeze.value), ("loop", False))

    # --- 8: where the player stands
    def test_the_place_of_the_player_is_read_once(self) -> None:
        """It was read once for each region."""
        game = self.game()
        game.zones += [se.Zone("TimeOfDayVolume", game.sky, se.GRASS, (5000.0 + i * 1000, 400.0)) for i in range(40)]
        reads = [0]

        class Spot:
            def __getattr__(self, name: str) -> float:
                reads[0] += name in ("X", "Y", "Z")
                return 0.0
        game.pc.Pawn.K2_GetActorLocation = Spot
        game.run(3, FRAME)
        self.assertGreater(len(game.director.world._known), 40)
        reads[0] = 0
        game.director._look_around()              # the simulated game asks for the place as well, but not in here
        self.assertEqual(reads[0], 3)

    # --- 10: the first look at a new map
    def test_a_map_is_new_until_a_look_has_gone_through(self) -> None:
        game = self.game(time=0.42)
        game.run(40, 0.1)
        before = game.sky.now
        game.pc.Pawn = None
        game.run(2, 0.1)
        sky = se.Sky(se.vanilla_layers(), True, 0.1)
        game.travel()
        game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS)]
        self.refuse(se.Library, "GetAllActorsOfClass", 2)                    # the sky, the photo mode, the regions
        game.run(5, 0.1)
        self.assertAlmostEqual(game.sky.now, before, delta=0.002, msg="the day goes on")
        self.refused()

    # --- 11: the shelter
    def test_the_shelter_does_not_close_in_one_look(self) -> None:
        """A downpour, and the snow all but there: then the sky turns, slowly."""
        cover = sys.modules["weather_time_ultra.cover"]
        for speed, begin, most in ((0.00001, 0.70, 0.11), (0.0005, 0.70, 0.11), (0.05, 0.30, 0.3), (0.1, 0.30, 0.6)):
            ground, types = cover.Cover(), [0.0, 1.0, begin, 0.0, 1.0]
            for _ in range(60):
                ground.step(tuple(types), None, 0.1, 45.0)
            last, worst = ground._reaches, 0.0
            for _ in range(60):
                if types[2] + speed > 0.7499:     # the next one is the yes
                    break
                types[2] += speed
                ground.step(tuple(types), None, 0.1, 45.0)
                worst, last = max(worst, last - ground._reaches), ground._reaches
            self.assertLessEqual(worst, most, speed)
            if speed >= 0.05:
                self.assertLess(last, 0.05, "but it is shut when the yes comes, however quickly")

    # --- 12: the window closed without a body
    def test_the_game_gets_its_input_back_when_the_body_is_back(self) -> None:
        for menu in (False, True):
            game, _window = self.open()
            modes: list[str] = []
            with unittest.mock.patch.object(standins.Library, "SetInputMode_GameOnly", lambda _self, *_args: modes.append("game"), create=True):
                body, game.pc.Pawn = game.pc.Pawn, None
                game.run(1.5, 0.1)
                game.tap("Escape")
                game.run(1, 0.1)
                self.assertEqual(modes, [])
                game.pc.Pawn, game.pc.bShowMouseCursor = body, menu
                game.run(5, 0.1)
            self.assertEqual(modes, [] if menu else ["game"], "once; a menu does it itself")

    def test_the_same_in_the_world_of_a_friend(self) -> None:
        game, window = self.open()
        modes: list[str] = []
        with unittest.mock.patch.object(standins.Library, "SetInputMode_GameOnly", lambda _self, *_args: modes.append("game"), create=True):
            game.pc.Pawn = None
            game.run(0.5, 0.1)
            sky = se.Sky(se.vanilla_layers(), False, 0.4)
            game.travel(authority=False)
            game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS)]
            body, game.pc.Pawn = game.pc.Pawn, None                          # still loading
            game.run(2, 0.1)
            self.assertFalse(window.is_open)
            game.pc.Pawn = body
            game.run(3, 0.1)
        self.assertEqual(modes, ["game"])


if __name__ == "__main__":
    unittest.main()
