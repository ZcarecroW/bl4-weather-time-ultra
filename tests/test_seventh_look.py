"""What the check of 0.17.1 found, each with its proof: long sessions, limits, and what the mod no longer asks.   python -I tests/test_seventh_look.py"""

import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

FRAME = 1 / 60


class Look(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, **named: Any) -> se.Session:
        game = se.Session(self.tmp, **{"time": 0.3, **named})
        game.settings.stories_on.value = False
        game.run(2)
        return game

    def open(self, tab: str = "stories") -> tuple[se.Session, Any]:
        game = self.game()
        game.package.window.tab = tab
        game.press("F2")
        game.run(2, FRAME)
        return game, game.package.window

    @staticmethod
    def button(game: se.Session, window: Any, label: str) -> Any:
        return next(b for b in window.buttons if b.label == game.word(label) or b.label.startswith(game.word(label) + ":"))


class SeventhLook(Look):
    # --- a weather that the game did not take for a while
    def held_by_a_script(self, game: se.Session, look: str, seconds: float = 40) -> None:
        """A boss fight holds its own weather: whatever else is asked for is gone."""
        ask, game.sky.ask = game.sky.ask, lambda _base, _forecast: None
        game.do(lambda: game.director.choose(look), seconds)
        self.assertTrue(game.director.keeper.refused)
        game.sky.ask = ask

    def test_a_weather_is_not_given_up_for_good(self) -> None:
        for look, layer in (("aurora", "WTU_Aurora"), ("rain", "G_Rain_Medium")):
            game = self.game()
            self.held_by_a_script(game, look)
            game.run(60)
            self.assertNotEqual(game.sky.weather.get(se.GRASS), layer, "not yet: the game may not know it at all")
            game.run(620, 0.1)
            self.assertEqual(game.sky.weather[se.GRASS], layer)
            self.assertFalse(game.director.keeper.given_up("tod_world_p", layer, game.director.played))

    def test_a_new_map_is_a_new_beginning(self) -> None:
        game = self.game()
        self.held_by_a_script(game, "aurora")
        game.zones = [se.Zone("WorldTimeOfDayActor", game.sky, se.GRASS)]
        game.travel()
        game.run(5)
        self.assertEqual(game.sky.weather[se.GRASS], "WTU_Aurora")

    def test_a_weather_the_game_never_takes_is_asked_for_seldom(self) -> None:
        game = self.game()
        game.sky.ask = lambda _base, _forecast: None
        game.do(lambda: game.director.choose("aurora"), 60)
        before = game.sky.updates
        game.run(3600, 0.25)
        self.assertLess(game.sky.updates - before, 300, "six times in an hour, three tries for the new one and for its stand-in")

    # --- the log
    def test_errors_that_differ_each_time_do_not_fill_the_disk(self) -> None:
        game = self.game()
        helpers = game.part("helpers")

        def fails(number: int) -> None:
            raise ValueError(f"at 0x{number:x} " + "x" * 5000)

        for number in range(500):
            helpers.attempt("a test", fails, number)
        self.assertEqual(len(standins.ERRORS), helpers.KINDS)
        self.assertIn("not written any more", standins.ERRORS[-1])
        self.assertLessEqual(len(helpers.problems["a test"]), 500)
        self.assertIn("0x1f3", helpers.problems["a test"], "the report still knows the last one")
        helpers.attempt("another part", fails, 1)
        self.assertEqual(len(standins.ERRORS), helpers.KINDS + 1)
        standins.ERRORS.clear()

    def test_the_report_does_not_tell_where_the_game_lies(self) -> None:
        game = self.game()
        game.lines.clear()
        game.mod.commands[0].run()
        text = "\n".join(game.lines)
        self.assertIn("file of this mod: sdk_mods/settings/weather_time_ultra.json", text)
        self.assertIn("file of this mod: OakGame/Content/Paks/WeatherTimeUltra_999_P.pak", text)
        self.assertNotIn(self.tmp.name, text)

        def held(file: Path) -> None:
            raise PermissionError(13, "Permission denied", str(file))
        game.part("helpers").attempt("save the settings", held, game.settings_path)
        game.lines.clear()
        game.mod.commands[0].run()
        self.assertIn("PROBLEM save the settings: PermissionError", "\n".join(game.lines))
        self.assertIn("<game>", "\n".join(game.lines))
        game.package.take_out()
        self.assertTrue(any("deleted" in line for line in game.lines))
        for line in (*game.lines, *standins.ERRORS):
            self.assertNotIn(self.tmp.name, line)
        standins.ERRORS.clear()

    # --- names of keys out of the settings file
    def test_no_strange_name_of_a_key_reaches_the_game(self) -> None:
        """The game keeps each name it hears for good, and stops at one of more than 1,023 letters."""
        for name in ("x" * 5000, "", "F2\0", "\u202eF2", 7, ["F2"]):
            settings = {"options": {}, "keybinds": {"Open the window": name, "Freeze time / let it run": "K", "Surprise me": None}, "enabled": True}
            game = se.Session(self.tmp, settings=json.dumps(settings))
            game.run(1)
            binds = {bind.identifier: bind.key for bind in game.mod.keybinds}
            self.assertEqual((binds["Open the window"], binds["Freeze time / let it run"], binds["Surprise me"]), ("F2", "K", None), repr(name)[:40])
            self.assertIn("key for Open the window", "".join(game.mod.carried))
            game.mod.keybinds[0].key = name       # and by whatever other way
            game.run(1)
            self.assertLessEqual(set(game.package._keys), {"F2"})

    # --- zones are asked once, not every second
    def count_bounds(self, game: se.Session) -> list[Any]:
        asked: list[Any] = []
        for zone in game.zones[1:]:
            plain = type(zone).GetActorBounds
            zone.__dict__["GetActorBounds"] = lambda *args, zone=zone, plain=plain: (asked.append(zone), plain(zone, *args))[1]
        return asked

    def test_zones_that_stay_are_asked_seldom(self) -> None:
        game = self.game()
        asked = self.count_bounds(game)
        game.run(60, 0.05)
        self.assertLessEqual(len(asked), 3 * len(game.zones))
        for x, base in ((1000.0, se.SNOW), (2000.0, se.BURN), (0.0, se.GRASS)):
            game.stand(x)
            game.run(1.5)
            self.assertEqual(game.director.place, ("tod_world_p", base), "the host walks, the zones do not")

    def test_a_zone_that_is_only_just_coming(self) -> None:
        """Its box has no size yet when it is seen for the first time."""
        game = self.game()
        late = se.Zone("TimeOfDayVolume", game.sky, se.SNOW, (5000.0, 0.0))
        game.zones.append(late)
        game.stand(5100.0)
        game.run(3)
        self.assertEqual(game.director.place[1], se.GRASS)
        late.box = (5000.0, 400.0)
        game.run(1.5)
        self.assertEqual(game.director.place[1], se.SNOW)

    def test_a_new_zone_where_an_old_one_was(self) -> None:
        """The game may put a new object at the address of one it has thrown away."""
        game = self.game()
        old = game.zones[2]
        game.stand(1000.0)
        game.run(1.5)
        self.assertEqual(game.director.place[1], se.SNOW)
        new = se.Zone("TimeOfDayVolume", game.sky, se.BURN, (1000.0, 400.0))
        new.__dict__["_number"] = old._number
        game.zones[2] = new
        standins.free(old)
        game.run(1.5)
        self.assertEqual(game.director.place[1], se.BURN)

    def test_only_what_is_there_is_remembered(self) -> None:
        game = self.game()
        for i in range(50):
            zone = se.Zone("TimeOfDayVolume", game.sky, se.SNOW, (9000.0 + i, 1.0))
            game.zones.append(zone)
            game.run(1.1)
            game.zones.remove(zone)
            standins.free(zone)
        game.run(1.1)
        self.assertEqual(len(game.director.world._known), len(game.zones))

    # --- the key of the window
    def looks(self, game: se.Session, seconds: float = 2.0) -> float:
        """How often a second the game is asked whether a key is down."""
        count, is_down = [0], game.pc.IsInputKeyDown

        def asked(key: Any) -> bool:
            count[0] += 1
            return is_down(key)
        game.pc.IsInputKeyDown = asked
        game.run(seconds, FRAME)
        game.pc.IsInputKeyDown = is_down
        return count[0] / seconds

    def test_the_key_is_asked_for_less_once_the_sdk_has_noticed_it(self) -> None:
        game = self.game()
        self.assertGreater(self.looks(game), 19)
        game.press("F2")                          # through the SDK
        game.run(0.5, FRAME)
        self.assertTrue(game.package.window.is_open)
        game.tap("Escape")
        game.run(0.5, FRAME)
        self.assertFalse(game.package.window.is_open)
        self.assertLess(self.looks(game), 12)
        for _ in range(5):                        # and should the SDK miss it from now on: the net is still there
            game.held.add("F2")
            game.run(0.12, FRAME)
            game.held.discard("F2")
            game.run(0.4, FRAME)
            self.assertTrue(game.package.window.is_open)
            game.tap("Escape")
            game.run(0.3, FRAME)
            self.assertFalse(game.package.window.is_open)

    def test_without_the_sdk_the_net_stays_as_tight_as_it_was(self) -> None:
        game = self.game()
        game.held.add("F2")
        game.run(0.05, FRAME)
        game.held.discard("F2")
        game.run(0.3, FRAME)
        self.assertTrue(game.package.window.is_open)
        game.tap("Escape")
        game.run(0.3, FRAME)
        self.assertGreater(self.looks(game), 19)

    def test_a_game_that_gives_the_question_for_a_key_only_the_long_way(self) -> None:
        with unittest.mock.patch.object(se.ClassPath, "_find", side_effect=ValueError("no such function")):
            game = self.game()
            game.held.add("F2")
            game.run(0.1, FRAME)
            game.held.discard("F2")
            game.run(0.5, FRAME)
            self.assertTrue(game.package.window.is_open)
            for key, tab in (("Gamepad_RightShoulder", "weather"), ("Gamepad_RightShoulder", "stories")):
                game.tap(key)
                self.assertEqual(game.package.window.tab, tab)
            game.tap("Escape")
            self.assertFalse(game.package.window.is_open)
        self.assertIn("find the question for a key", standins.ERRORS[0])
        self.assertTrue(all("block the keys" in line or "free the keys" in line for line in standins.ERRORS[1:]), standins.ERRORS)
        standins.ERRORS.clear()

    # --- the mouse
    def rest_on(self, game: se.Session, window: Any, label: str) -> Any:
        """The mouse goes to this button and stays there."""
        for button in window.buttons:
            button.widget().hovered = False
        button = self.button(game, window, label)
        button.widget().hovered = True
        game.run(1.0, FRAME)
        self.assertIs(window._hot, button)
        return button

    def test_the_lit_button_is_asked_in_every_frame(self) -> None:
        game, window = self.open()
        self.rest_on(game, window, "tab.time").widget().checked = True
        game.run(2 * FRAME, FRAME)
        self.assertEqual(window.tab, "time")
        self.assertTrue(window._believes)

    def test_whoever_leaves_the_lit_button_finds_all_others_awake(self) -> None:
        for label in ("tab.start", "close", "stories.none", "stories.stay"):
            game, window = self.open()
            old = self.rest_on(game, window, "tab.time")
            old.widget().hovered = False          # in one frame he is there, and has clicked in the next
            new = self.button(game, window, label)
            new.widget().hovered = True
            game.run(0.14, FRAME)
            self.assertIs(window._hot, new, label)

    def test_a_game_that_says_the_mouse_is_elsewhere(self) -> None:
        """Then the first click comes half a second late at most, and all others at once."""
        game, window = self.open()
        self.rest_on(game, window, "tab.settings")
        for turn, wait in enumerate((0.55, 0.2, 0.2, 0.2)):
            tab = ("tab.time", "tab.weather")[turn % 2]
            self.button(game, window, tab).widget().checked = True
            game.run(wait, FRAME)
            self.assertEqual("tab." + window.tab, tab, turn)
            self.assertFalse(window._believes)
            game.run(1, FRAME)
        window.close()
        game.run(0.5, FRAME)
        game.press("F2")
        self.assertTrue(window._believes, "a new window, a new chance")

    def test_arrow_keys_say_nothing_about_the_mouse(self) -> None:
        game, window = self.open()
        self.rest_on(game, window, "tab.settings")
        game.tap("Down")
        game.run(1, FRAME)
        self.assertIsNotNone(window._chosen)
        self.button(game, window, "tab.time").widget().checked = True
        game.run(0.15, FRAME)
        self.assertEqual(window.tab, "time")
        self.assertTrue(window._believes)

    def test_one_click_on_the_time_bar_is_never_lost(self) -> None:
        """The slider is looked at less often than before, but always before it is put back to the time of the clock."""
        game, window = self.open("time")
        for i in range(40):
            hour = 9.0 + i % 7
            game.run(0.5 + i * FRAME, FRAME)
            window._live["slider"]().value = hour
            game.run(0.5, FRAME)
            self.assertAlmostEqual(game.part("daytime").hour_of(game.sky.now), hour, delta=0.2, msg=str(i))

    def test_hold_to_rewind_with_the_mouse(self) -> None:
        game, window = self.open("time")
        button = next(b for b in window.buttons if b.hold == -1)
        for hovered in (True, False):             # whatever the game says about it
            button.widget().hovered, button.widget().pressed = hovered, True
            game.run(0.15, FRAME)
            self.assertEqual(game.director.clock.scrub, -1, hovered)
            next(b for b in window.buttons if b.hold == -1).widget().pressed = False
            game.run(2 * FRAME, FRAME)
            self.assertEqual(game.director.clock.scrub, 0)
            game.run(1, FRAME)

    # --- switching off
    def test_switching_off_goes_on_whatever_fails(self) -> None:
        for name in ("save", "regions"):
            game = self.game(guests=1)
            game.do(game.director.toggle_freeze, 3)
            game.do(lambda game=game: game.director.choose("midnight_snow"), 40)
            self.assertTrue(game.sky.bTimeOfDayPaused and game.director.world.base)
            holder = game.director if name == "save" else game.director.world

            def fails(*_args: Any, name: str = name) -> None:
                raise RuntimeError(name)
            setattr(holder, name, fails)
            game.mod.disable()
            self.assertFalse(game.sky.bTimeOfDayPaused, name)
            game.run(8, 0.1)                      # a weather that is not to be had holds the sky below it back for three seconds, not for ever
            self.assertEqual(game.director.world.base, "", name)
            self.assertEqual([zone.base for zone in game.zones], [zone.StartLayer for zone in game.zones])
            self.assertFalse(game.package.aftercare.get_active_count(), "and that is the end")
            self.assertTrue(standins.ERRORS)
            standins.ERRORS.clear()


class SecondReader(Look):
    """What somebody found who had not written the code."""

    # --- 1, 12: regions that the world loads while one travels
    def stream(self, game: se.Session, minutes: float = 4.0) -> list[str]:
        """Every twenty seconds a region is dropped and loaded again, as a new object with its old name. Says which base skies were laid over them."""
        told: list[str] = []
        plain = se.Zone.TransitionBaseLayer

        def counted(zone: se.Zone, base: str, seconds: float) -> None:
            told.append(base)
            plain(zone, base, seconds)
        with unittest.mock.patch.object(se.Zone, "TransitionBaseLayer", counted):
            for _ in range(round(minutes * 3)):
                old = game.zones.pop(1)
                game.run(1.5, 0.1)
                game.zones.append(self.again(game, old))
                game.run(18.5, 0.1)
        return told

    @staticmethod
    def again(game: se.Session, old: se.Zone) -> se.Zone:
        new = se.Zone("TimeOfDayVolume", game.sky, old.StartLayer, old.box)
        new.Name = game.sky.names[str(new._number)] = old.Name
        if str(old._number) in game.sky.bases:    # the game keeps the order under the name
            game.sky.bases[str(new._number)] = game.sky.bases[str(old._number)]
        standins.free(old)
        return new

    def test_a_combination_that_is_gone_costs_nothing_any_more(self) -> None:
        game = self.game()
        self.assertEqual(self.stream(game, 1), [])
        game.do(lambda: game.director.choose("yard_time"), 30)
        self.assertEqual(set(self.stream(game, 1)), {game.director.world.base}, "under it every one that comes gets it")
        game.do(game.director.free, 60)
        game.arrive()
        rounds = game.sky.light.rounds
        self.assertEqual(self.stream(game), [])
        self.assertLess(game.sky.light.rounds - rounds, 12)
        self.assertEqual({zone.base for zone in game.zones}, {se.GRASS, se.SNOW, se.BURN})
        self.assertLessEqual(len(game.director.world._based), 4 + 3)

    def test_a_region_that_was_away_when_the_combination_went(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("frozen_desert"), 30)
        away = game.zones.pop(2)
        game.do(game.director.free, 60)
        came = self.again(game, away)
        self.assertEqual(came.base, se.BURN)
        game.zones.append(came)
        before = game.sky.updates
        game.run(4)
        self.assertEqual(came.base, se.SNOW)
        self.assertGreater(game.sky.updates, before, "and friends hear of it at once")
        self.assertEqual(game.director.world.lent, {})

    def test_two_regions_with_one_name(self) -> None:
        for off in (False, True):
            game = self.game()
            twins = [se.Zone("TimeOfDayVolume", game.sky, se.SNOW, (x, 100.0)) for x in (5000.0, 7000.0)]
            for twin in twins:
                twin.Name = game.sky.names[str(twin._number)] = "TimeOfDayVolume_1"
            game.zones += twins
            game.run(2)
            game.do(lambda game=game: game.director.choose("frozen_desert"), 10)
            self.assertEqual({twin.base for twin in twins}, {se.BURN})
            if off:
                for twin in twins:
                    game.zones.remove(twin)
                game.run(3)
                game.mod.disable()
                game.run(3)
                game.zones += twins
                game.run(5)
            else:
                game.do(game.director.free, 60)
            self.assertEqual(({twin.base for twin in twins}, game.director.world.lent), ({se.SNOW}, {}), off)

    def test_friends_hear_of_a_region_that_loads_under_a_combination(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("yard_time"), 90)
        game.arrive()
        game.run(30)
        before = game.sky.updates
        game.zones.append(se.Zone("TimeOfDayVolume", game.sky, se.SNOW, (9000.0, 10.0)))
        game.run(3)
        self.assertGreater(game.sky.updates, before)

    # --- 2: taking the mod out
    def test_a_double_click_does_not_take_the_mod_out(self) -> None:
        for pause in (0.05, 0.1, 0.15, 0.2, 0.3, 0.5):
            game, window = self.open("settings")
            for _ in range(2):
                button = next(b for b in window.buttons if b.label in (game.word("remove"), game.word("remove.sure")))
                game.point(button).checked = True
                game.run(pause, FRAME)
            game.run(3, FRAME)
            self.assertTrue(game.listed and game.settings_path.exists(), pause)
            if pause >= 0.15:
                game.click("remove.sure")         # read, and meant
                self.assertFalse(game.settings_path.exists())

    # --- 3: somebody else holds the clock
    def test_nobody_is_fought_ten_times_a_second(self) -> None:
        for mode in ("freeze", "loop", "real", "skip"):
            game = self.game(guests=1)
            d = game.director
            game.do({"freeze": lambda: d.freeze(True), "loop": lambda: d.set_loop(8.0, 10.0, 1.0), "real": lambda: d.set_clock("real"), "skip": lambda: d.set_skip("night")}[mode], 5)
            other = (game.sky.now + 0.4) % 1.0 if mode != "skip" else game.part("daytime").fraction_of(23.0)
            draws = game.sky.draws
            for _ in range(300):
                game.sky.TimeOfDay = game.sky.now = other
                game.sky.draw()
                game.run(0.1)
            self.assertLessEqual(game.sky.draws - draws, 7, mode)
            game.run(6)
            self.assertGreater(abs((game.sky.now - other + 0.5) % 1.0 - 0.5), 0.1, "and when he has stopped, the clock is where it belongs")

    def test_a_wish_of_the_player_never_waits_for_that(self) -> None:
        game = self.game()
        d, hour = game.director, game.part("daytime").hour_of
        for _ in range(4):                        # to and fro, much quicker than every five seconds
            game.do(lambda: d.set_loop(18.5, 20.0, 0.5), 0.5)
            self.assertAlmostEqual(hour(game.sky.now), 18.5, delta=0.1)
            game.do(lambda: [d.set_clock("game"), d.set_hour(12.0)], 0.5)
            self.assertAlmostEqual(hour(game.sky.now), 12.0, delta=0.1)
        game.do(d.toggle_freeze, 0.5)
        for wanted in (22.0, 9.0, 22.0, 9.0):
            game.do(lambda wanted=wanted: d.set_hour(wanted), 0.5)
            self.assertAlmostEqual(hour(game.sky.now), wanted, delta=0.1)

    def test_the_clock_is_right_at_once_on_every_new_map(self) -> None:
        game = self.game()
        game.do(lambda: game.director.set_hour(22.0), 1)
        game.do(game.director.toggle_freeze, 1)
        for _ in range(3):
            game.sky.now = game.sky.TimeOfDay = 0.2                         # a map begins with the morning
            game.sky.bTimeOfDayPaused = False
            game.zones = [se.Zone("WorldTimeOfDayActor", game.sky, se.GRASS)]
            game.travel()
            game.run(1.2)
            self.assertAlmostEqual(game.part("daytime").hour_of(game.sky.now), 22.0, delta=0.1)

    def test_leaving_out_the_night_is_at_once_for_the_player(self) -> None:
        game = self.game()
        d, day = game.director, game.part("daytime")
        for _ in range(3):
            game.do(lambda: d.set_skip("none"), 0.3)
            game.do(lambda: d.set_hour(23.0), 0.5)
            self.assertTrue(day.is_night(game.sky.now))
            game.do(lambda: d.set_skip("night"), 0.5)
            self.assertFalse(day.is_night(game.sky.now))

    # --- 4: a scene that takes no weather
    def test_no_weather_is_given_up_during_a_scene(self) -> None:
        """Whether the game carries out such a wish during a cutscene is not known: here it forgets it."""
        for seconds in (5, 15, 40, 90):
            game = self.game()
            game.sky.bUseCinematicTimeOfDay = True
            ask, game.sky.ask = game.sky.ask, lambda _base, _forecast: None
            game.do(lambda game=game: game.director.choose("aurora"), seconds)
            game.sky.ask, game.sky.bUseCinematicTimeOfDay = ask, False
            game.run(20)
            self.assertEqual((game.director.keeper.refused, game.sky.weather[se.GRASS]), ({}, "WTU_Aurora"), seconds)

    # --- 5: a time that was asked for and has to wait
    def test_an_old_wish_for_a_time_does_not_come_back(self) -> None:
        hour = self.game().part("daytime").hour_of
        for how in ("off", "reset", "reset in a scene"):
            game = self.game()
            before = hour(game.sky.now)
            if how == "reset in a scene":
                game.sky.bUseCinematicTimeOfDay = True
                game.run(1)
            else:
                game.pause(1)
            game.press("Day / night")
            game.pause(1) if how != "reset in a scene" else game.run(1)
            self.assertIsNotNone(game.director.clock.jump_to)
            if how == "off":
                game.mod.disable()
                game.run(10)
                game.mod.enable()
            else:
                game.package.BUTTONS["reset"].on_press()
                game.pause(1) if how == "reset" else game.run(1)
                game.sky.bUseCinematicTimeOfDay = False
            game.run(5)
            self.assertAlmostEqual(hour(game.sky.now), before, delta=0.2, msg=how)

    # --- 6: a mod that lies there unpacked
    def test_an_unpacked_mod_is_not_called_gone(self) -> None:
        game = self.game()
        game.package.take_out()
        self.assertIn("src/weather_time_ultra", "\n".join(game.lines))
        leaving = game.part("leaving")
        self.assertEqual(leaving.unpacked(r"C:\G\sdk_mods\weather_time_ultra.sdkmod\weather_time_ultra\__init__.py"), "", "also when the file is gone already")
        self.assertEqual(leaving.unpacked(r"C:\G\sdk_mods\weather_time_ultra\__init__.py"), "sdk_mods/weather_time_ultra")

    # --- 7: the clock as if the mod had never been there
    def test_the_clock_of_a_game_without_the_mod(self) -> None:
        def body(game: se.Session, run: Any) -> None:
            game.pc.Pawn, pawn = None, game.pc.Pawn
            run(600)
            game.pc.Pawn = pawn
            run(5)

        def off(game: se.Session, run: Any, menu: float, again: bool, days: float = 0.0) -> None:
            game.mod.disable()
            run(60)
            game.pause(menu, 0.5)
            run(60 + days * se.DAY)
            if again:
                game.mod.enable()
                run(60)

        cases = {"nothing": lambda game, run: None, "off": lambda game, run: off(game, run, 0, False), "off, long in menus": lambda game, run: off(game, run, 1200, False),
                 "off and on, long in menus": lambda game, run: off(game, run, 1200, True), "off for more than a day": lambda game, run: off(game, run, 600, True, 1.2),
                 "a menu while it is on": lambda game, run: game.pause(1200, 0.5), "without a body": body,
                 "off, on and off again in one frame": lambda game, run: (game.mod.disable(), run(1800), game.mod.enable(), game.mod.disable(), run(300)),
                 "off, on and off again in a menu": lambda game, run: (game.mod.disable(), run(1800), game.pause(1), game.mod.enable(), game.pause(3), game.mod.disable(), game.pause(1), run(300)),
                 "off, on, off, on, with play between": lambda game, run: (game.mod.disable(), run(600), game.mod.enable(), run(60), game.mod.disable(), game.pause(600, 0.5), run(60), game.mod.enable(), run(30)),
                 "taken out without a body": lambda game, run: (setattr(game.pc, "Pawn", None), run(300)),
                 "off without a body": lambda game, run: (setattr(game.pc, "Pawn", None), run(300), game.mod.disable(), run(60)),
                 "frozen, then off": lambda game, run: (game.director.wishes.append(lambda: game.director.freeze(True)), run(100), game.mod.disable(), run(300), game.pause(300, 0.5), game.mod.enable(), run(60))}
        for name, what in cases.items():
            game, world = self.game(), [2.0]

            def run(seconds: float, game: se.Session = game, world: list[float] = world) -> None:
                game.run(seconds, 0.25 if seconds > 1000 else 0.1)
                world[0] += seconds
            game.director.wishes.append(lambda game=game: game.director.set_hour(23.0))
            run(60)
            what(game, run)
            game.package.take_out()
            run(0.1)
            right = (0.3 + world[0] / se.DAY) % 1.0
            self.assertLess(abs((game.sky.now - right + 0.5) % 1.0 - 0.5) * se.DAY, 15.0, name)

    def test_a_mission_that_sets_the_clock_while_the_mod_is_off(self) -> None:
        game = self.game()
        game.do(lambda: game.director.set_hour(23.0), 10)
        game.mod.disable()
        game.run(30)
        game.sky.jump(0.55)
        game.run(30)
        game.package.take_out()
        game.run(0.1)
        self.assertAlmostEqual(game.sky.now, 0.55 + 30 / se.DAY, delta=0.003, msg="so it would stand without the mod, too")

    # --- 8: buttons that do nothing
    def test_a_tick_on_a_button_that_did_nothing_is_no_click_later(self) -> None:
        game, window = self.open("lottery")
        window.tickets_of = "vanilla"
        s, name = game.settings, "poison"
        s.tickets.value = {"clear": 3}
        window._draw(game.pc)
        game.run(1, FRAME)

        def minus() -> Any:
            at = next(i for i, b in enumerate(window.buttons) if b.label == game.word("look." + name))
            return window.buttons[at + 1]
        self.assertIsNone(minus().action)
        minus().widget().checked = True           # somebody clicks on it all the same
        game.run(1, FRAME)
        s.tickets.value = {"clear": 3, name: 2}
        window._draw(game.pc)
        self.assertIsNotNone(minus().action)
        game.run(1, FRAME)
        self.assertEqual(s.tickets.value, {"clear": 3, name: 2})
        game.point(minus()).checked = True
        game.run(0.3, FRAME)
        self.assertEqual(s.tickets.value, {"clear": 3, name: 1})

    # --- 9: a step that only waits
    def test_waiting_is_no_reason_to_look_around_all_the_time(self) -> None:
        game = self.game()
        looks, refresh = [0], game.director.world.refresh

        def counted() -> bool:
            looks[0] += 1
            return refresh()
        game.director.world.refresh = counted
        game.do(lambda: game.director.choose("noir"), 30)
        looks[0] = 0
        game.do(lambda: game.director.choose("rain"), 15)
        self.assertLess(looks[0], 40, "the neutral weather is on its way")
        self.assertEqual(self.after(game, 40), "G_Rain_Medium")
        game.do(lambda: game.director.choose("noir"), 30)
        game.do(lambda: game.director.choose("rain"), 1)
        looks[0] = 0
        game.pause(30)
        self.assertLess(looks[0], 40)

    @staticmethod
    def after(game: se.Session, seconds: float) -> str:
        game.run(seconds)
        return game.sky.weather[se.GRASS]

    # --- 10, 11: what the pages say
    def test_the_tiles_of_a_region_show_its_weather_only(self) -> None:
        game, window = self.open("weather")
        game.do(lambda: game.director.choose("clear"))
        game.do(lambda: game.director.choose("rain", "grass"))
        game.do(lambda: game.director.choose("snow", "snow"))
        rgb = game.part("pages").AMBER
        for region, lit in (("grass", {"rain"}), ("snow", {"snow"}), ("desert", {"clear"}), ("", {"rain", "snow", "clear"})):
            window.region = region
            window._draw(game.pc)
            looks = {game.word("look." + name): name for name, look in game.part("catalog").LOOKS.items() if look.group == "vanilla"}
            self.assertEqual({looks[b.label] for b in window.buttons if b.label in looks and b.box.tint == rgb}, lit, region)

    def test_the_minutes_on_the_page_stories_go_on(self) -> None:
        game, window = self.open("stories")
        game.settings.stories_on.value, game.settings.minutes.value = True, 30
        game.do(lambda: game.director.choose("rain"), 2)
        for passed in (2, 3):
            game.run(60 * passed, 0.1)
            window._used_at = game._now
            shown = " ".join(" ".join(w.text for w in se.drawn(game)).split())
            line = game.word("wait.weather_timed", game.word("look.rain"), game.director.minutes_left())
            self.assertIn(" ".join(line.split()), shown, "in the line above the stories, not only in the status line")


if __name__ == "__main__":
    unittest.main()
