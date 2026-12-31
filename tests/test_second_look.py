"""Mistakes that a second reader found before 0.13.0, who had not written the code. Each with the play that shows it.

    python -I tests/test_second_look.py
"""

import io
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402


class SecondLookTest(unittest.TestCase):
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

    def window(self, page: str = "", **named: Any) -> se.Session:
        game = self.game(**named)
        game.press("F2")
        game.run(0.5)
        if page:
            game.click("tab." + page)
            game.run(0.5)
        return game

    @staticmethod
    def dark(sky: Any) -> float:
        """Minutes of the game's day between the sky and the light on the world."""
        return abs((sky.light.seen[0] - sky.shown[0] + 0.5) % 1.0 - 0.5) * 1440

    # --- 1: light for friends
    def test_a_friends_light_after_a_jump_into_a_clock_that_moves(self) -> None:
        def slow(game: se.Session) -> None:
            game.settings.day_speed.value = game.settings.night_speed.value = 0.1
            game.director.set_clock("speed")
            game.run(2)

        cases = {"sunset": lambda g: g.director.wish(g.director.rules.loop("sunset")), "blue": lambda g: g.director.wish(g.director.rules.loop("blue")),
                 "own speed": lambda g: (slow(g), g.director.set_hour(22.0)), "real": lambda g: (g.director.set_hour(2.0), g.run(2), g.director.set_clock("real"))}
        for name, act in cases.items():
            game = self.game(guests=1, time=0.387)
            act(game)
            game.run(6)
            for sky in (game.sky, game.guests[0]):
                self.assertLess(self.dark(sky), 4, name)

    def test_the_fast_clock_still_runs_with_friends(self) -> None:
        game = self.game(guests=1)
        game.settings.day_speed.value = game.settings.night_speed.value = 30.0
        game.director.set_clock("speed")
        game.do(lambda: game.director.set_hour(8.0), 4)
        before = game.sky.now
        game.run(20)
        self.assertAlmostEqual((game.sky.now - before) % 1.0, 20 * 30 / se.DAY, delta=0.01)

    # --- 2: clicks that wait
    def test_a_click_below_a_question_is_lost_and_not_kept(self) -> None:
        game = self.window("start")
        s, window = game.settings, game.package.window
        game.do(lambda: s.put(s.lottery_on, True))
        reset = next(b for b in window.buttons if b.label == game.word("start.reset")).widget()
        game.click("look.heavy_rain")
        self.assertIsNotNone(window.question)
        shield = [i for i in se.drawn(game) if i.cls == "Button" and i.level >= 900 and i.w >= 1920]
        self.assertTrue(shield, "something catches the mouse over the page")
        reset.checked = True
        game.run(1)
        game.click("ask.no")
        game.run(1)
        self.assertTrue(s.lottery_on.value)

    def test_a_click_on_a_page_that_goes_does_not_press_another_tile_later(self) -> None:
        game = self.window("weather")
        window = game.package.window
        old = next(b for b in window.buttons if b.label == game.word("look.light_rain")).widget()
        game.click("tab.start")
        old.checked = True
        game.run(1)
        window.group = "storm"
        game.click("tab.weather")
        game.run(1)
        self.assertEqual((game.director.mode, game.director.look), ("free", ""))
        game.click("look.monsoon")                # and a real click still counts
        self.assertEqual(game.director.look, "monsoon")

    # --- 3: forward sticks
    def test_time_stops_racing_when_everything_is_let_go(self) -> None:
        for press, away in (("Enter", "Down"), ("Gamepad_FaceButton_Bottom", "Gamepad_DPad_Down"), ("Gamepad_FaceButton_Bottom", "Gamepad_RightShoulder")):
            game = self.window()
            window = game.package.window
            window._chosen = next(b for b in window.buttons if b.hold == 1).centre
            game.held.add(press)
            game.run(0.5)
            self.assertEqual(game.director.clock.scrub, 1)
            game.tap(away)
            game.held.clear()
            game.run(0.3)
            self.assertEqual(game.director.clock.scrub, 0, (press, away))

    def test_let_go_with_the_mouse_while_the_window_is_drawn_anew(self) -> None:
        game = self.window()
        window = game.package.window
        widget = next(b for b in window.buttons if b.hold == 1).widget()
        widget.pressed = True
        game.run(0.3)
        self.assertEqual(game.director.clock.scrub, 1)
        window._draw(game.pc)
        widget.pressed = False
        game.run(0.3)
        self.assertEqual(game.director.clock.scrub, 0)

    # --- 4: what was let go stays gone
    def test_a_crash_right_after_letting_go(self) -> None:
        for let_go in ("free", "reset"):
            game = self.game()
            game.do(lambda: game.director.choose("red_night"), 40)
            game.do(getattr(game.director, let_go), 1)
            saved = dict(se.SAVED)                # nobody saves any more: the game is killed
            again = self.game(saved=saved)
            self.assertEqual((again.director.mode, again.director.look, again.sky.held), ("free", "", set()), let_go)

    # --- 5: a story and "leave out the night"
    def test_a_story_does_not_fight_with_the_night_that_is_left_out(self) -> None:
        game = self.game(time=0.3)
        d = game.director
        d.set_skip("night")
        question = d.rules.story("iron_in_the_air")
        self.assertIn(game.word("change.skip_off", game.word("skip.night")), [change.text for change in question.changes])
        game.do(lambda: d.tell("rewind_day", asked=False))                     # one that begins by itself keeps its hands off
        self.assertFalse(d.teller.moves_time)
        d.wish(question)
        self.assertEqual(game.settings.skip_part(), "none")
        self.assertTrue(d.teller.moves_time)

    # --- 6: a region while a combination is there
    def test_a_region_after_a_combination(self) -> None:
        for look, climate, base, layer in (("heavy_snow", "snow", se.SNOW, "M_Snow_Heavy"), ("heavy_dust", "desert", se.BURN, "S_Dust_Heavy")):
            game = self.game()
            d = game.director
            game.do(lambda: d.choose("frozen_desert"), 5)
            question = d.rules.weather(look, climate)
            self.assertEqual([change.text for change in question.changes], [game.word("change.weather_goes", game.word("look.frozen_desert"))])
            game.do(lambda question=question: d.wish(question), 12)
            self.assertEqual(game.sky.weather[base], layer)
            self.assertEqual({zone.base for zone in game.zones}, {se.GRASS, se.SNOW, se.BURN})
            self.assertEqual(game.sky.held, {base}, "nothing for the others")

    # --- 7: work that never ends
    def test_an_unloaded_region_is_no_reason_to_hurry(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("heavy_rain"), 5)
        gone = game.zones.pop()
        standins.free(gone)
        game.do(lambda: game.director.set_hour(15.0), 5)
        self.assertFalse(game.steps_left)

    # --- 8: pulling and rewinding past a rule
    def test_pulling_the_sun_into_the_night_that_is_left_out(self) -> None:
        game = self.window()
        game.director.set_skip("night")
        window = game.package.window
        for step in range(30):
            if window.question is not None:
                break
            window._live["slider"]().value = 12 + step * 0.4
            game.run(0.1)
        self.assertEqual([c.text for c in window.question.changes], [game.word("change.skip_off", game.word("skip.night"))])

    def test_rewind_asks_when_it_is_let_go(self) -> None:
        game = self.window()
        d, window = game.director, game.package.window
        d.set_loop(8.0, 17.0, 1.0)
        game.run(1)
        game.do(lambda: d.set_hour(16.0))
        widget = next(b for b in window.buttons if b.hold == 1).widget()
        widget.pressed = True
        game.run(3)
        widget.pressed = False
        game.run(1.5)
        reached = d.hour
        self.assertGreater(reached, 18)
        self.assertEqual([c.text for c in window.question.changes], [game.word("change.clock_game", game.word("clock.loop"))])
        game.click("ask.yes")
        game.run(3)
        self.assertAlmostEqual(d.hour, reached, delta=0.3)
        self.assertEqual(game.settings.clock_mode(), "game")

    # --- 9: cutscenes
    def test_a_cutscene_swallows_no_wish(self) -> None:
        begun = 400 / se.DAY
        game = se.Session(self.tmp, time=begun, saved={"state": {"held": False, "time": 0.5}, "Weather stories": False})
        game.sky.bUseCinematicTimeOfDay = True
        game.run(8)
        game.sky.bUseCinematicTimeOfDay = False
        game.run(5)
        self.assertAlmostEqual(game.sky.now, 0.5, delta=0.01)
        game.sky.bUseCinematicTimeOfDay = True
        game.do(lambda: game.director.set_hour(22.0), 3)
        game.sky.bUseCinematicTimeOfDay = False
        game.run(3)
        self.assertAlmostEqual(game.director.hour, 22.0, delta=0.1)
        game.do(lambda: game.director.freeze(True), 5)
        rounds = game.sky.light.rounds
        game.sky.bUseCinematicTimeOfDay = True
        game.run(5)
        game.sky.bUseCinematicTimeOfDay = False
        game.run(5)
        self.assertGreaterEqual(game.sky.light.rounds - rounds, 2, "the scene had its own light")

    # --- 10: a weather the game never shows
    def test_a_refused_vanilla_weather_is_given_up(self) -> None:
        game = self.game()
        game.sky.ask = lambda _base, _forecast: None
        game.do(lambda: game.director.choose("rain"), 60)
        before = game.sky.updates
        game.run(120)
        self.assertLess(game.sky.updates - before, 5)

    # --- 11: the check of a download
    def test_a_zip_with_company_is_not_the_real_one(self) -> None:
        sys.path.insert(0, str(se.ROOT / "pack"))
        import verify
        files = {file.relative_to(se.MOD.parent).as_posix(): file.read_bytes() for file in verify.sources()}

        def packed(content: list[tuple[str, bytes]]) -> bytes:
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as target:
                for name, data in content:
                    target.writestr(name, data)
            return out.getvalue()

        good, evil = packed(list(files.items())), packed([("weather_time_ultra/__init__.py", b"import socket")])
        mod, pak = "sdk_mods/weather_time_ultra.sdkmod", ("OakGame/Content/Paks/WeatherTimeUltra_999_P.pak", b"")
        self.assertEqual(verify.differences(packed([(mod, good), pak])), [])
        for company in ([(mod, good), ("sdk_mods/a_helper.sdkmod", evil), pak], [(mod, good), ("setup.exe", b"MZ")],
                        [(mod, good), ("OakGame/Binaries/Win64/dsound.dll", b"MZ"), pak], [("readme/weather_time_ultra.sdkmod", good), (mod, evil), pak]):
            self.assertTrue(verify.differences(packed(company)), [name for name, _data in company])

    # --- 12: settings that cannot be written
    def test_a_settings_file_that_cannot_be_written(self) -> None:
        game = self.game()
        s, d = game.settings, game.director
        s.lottery_on.value = True
        game.run(1.5)

        def refused(*_args: Any) -> None:
            raise PermissionError(13, "read-only")

        with mock.patch.object(se.SavedMod, "save_settings", refused):
            game.do(lambda: d.wish(d.rules.weather("rain")), 1)
        self.assertEqual((s.lottery_on.value, d.look), (False, "rain"), "all of the wish, or it is worse than nothing")
        self.assertIn("save the settings", game.part("helpers").problems)
        standins.ERRORS.clear()

    # --- 13: the way back of a loop
    def test_the_way_back_of_a_loop_is_cheap_too(self) -> None:
        for name, speed, most in (("day", 1.0, 70), ("blue", 0.25, 25)):
            game = self.game(guests=1)
            start, end, _speed = game.part("presets").LOOPS[name]
            game.director.set_loop(start, end, speed)
            game.run(1)
            game.do(lambda end=end: game.director.set_hour(end - 0.05), 5)
            game.director.clock._way = -1
            game.run(95)                          # until the weather is there that the jump has brought, and its light for certain
            game.director.clock._way = -1
            before, rounds = game.sky.now, [sky.light.rounds for sky in (game.sky, game.guests[0])]
            game.run(60, 1 / 60)
            self.assertAlmostEqual((before - game.sky.now + 0.5) % 1.0 - 0.5, 60 * speed / se.DAY, delta=0.0006, msg="it really goes back")
            for sky, was in zip((game.sky, game.guests[0]), rounds, strict=True):
                self.assertLess(sky.light.rounds - was, most, name)

    # --- 14: "back to normal" from the menu of the SDK
    def test_back_to_normal_from_the_title_screen(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("rain"), 40)
        game.director.save(True)
        saved = dict(se.SAVED)
        game = se.Session(self.tmp, saved=saved)
        game.pc.Pawn = None                       # the title screen
        game.run(1)
        game.package.BUTTONS["reset"].on_press(None)
        game.run(1)
        game.travel()
        game.run(3)
        self.assertEqual((game.director.mode, game.sky.held), ("free", set()))

    def test_a_wish_does_not_wait_while_the_mod_is_off(self) -> None:
        game = self.game()
        game.mod.disable()
        game.press("Surprise me")
        game.mod.enable()
        game.run(3)
        self.assertEqual(game.director.mode, "free")

    # --- 15: a friend joins a frozen night
    def test_a_friend_who_joins_a_frozen_night(self) -> None:
        game = self.game()
        game.do(lambda: game.director.set_hour(23.0), 3)
        game.do(lambda: game.director.freeze(True), 5)
        friend = game.join()
        game.run(30)
        self.assertLess(self.dark(friend), 3)

    # --- 16: new things at old places in memory
    def test_a_new_object_at_an_old_address(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("frozen_desert"), 5)
        old = game.zones[-1]
        new = se.Zone("TimeOfDayVolume", game.sky, se.SNOW, old.box)
        new._number = old._number
        game.sky.bases.pop(str(old._number))
        standins.free(old)
        game.zones[-1] = new
        game.run(3)
        self.assertEqual(new.base, game.director.world.base)
        game = self.game()
        game.do(lambda: game.director.choose("frozen_desert"), 5)
        actor = game.zones[0]
        sky = se.Sky(se.vanilla_layers() | se.new_layers(), True, 0.1)
        fresh = se.Zone("WorldTimeOfDayActor", sky, se.GRASS)
        fresh._number = actor._number
        for zone in game.zones:
            standins.free(zone)
        game.sky, game.zones = sky, [fresh]
        game.run(3)
        self.assertEqual(fresh.base, game.director.world.base)

    # --- 17: the widgets vanish, the player stays
    def test_the_input_comes_back_when_only_the_widgets_vanish(self) -> None:
        game = self.window()
        for widget in [w for shown in game.widgets for w in (*shown.all_children(), shown)]:
            standins.free(widget)
        game.widgets.clear()
        game.run(1)
        self.assertFalse(game.package.window.is_open)
        self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False))
        self.assertEqual(game.contexts, ["AddMappingContext", "RemoveMappingContext"])

    # --- 18: settings edited by hand
    def test_settings_edited_by_hand(self) -> None:
        huge = 10 ** 400
        for state in ({"story": {"recent": [["x"], {}, 5]}, "time": 0.6}, {"story": {"story": "gold_rush", "beat": ["rush"]}, "time": 0.6},
                      {"look": "rain", "left": huge, "time": 0.6}, {"time": huge}, {"story": {"story": "gold_rush", "beat": "rush", "left": huge, "pace": huge}}):
            game = se.Session(self.tmp, saved={"state": state, "Weather stories": True, "lottery_tickets": {"rain": huge, "clear": 2}, "Weather lottery": True})
            game.run(3)
            self.assertGreater(game.director._story_at, 60, "a story begins after a while, not at once")
            game.press("F2")
            game.run(0.5)
            game.click("tab.lottery")
            game.click("group.vanilla")
            game.run(0.5)

    def test_settings_the_sdk_cannot_read(self) -> None:
        """It stops at the first impossible value, and the mod with it. Then it goes on with the defaults, and is on."""
        def refuse(_mod: Any) -> None:
            raise TypeError("float() argument must be a string or a real number, not 'NoneType'")

        with mock.patch.object(se.SavedMod, "load_settings", refuse, create=True):
            game = se.Session(self.tmp)
            game.mod.load_settings()
            self.assertTrue(game.mod.damaged)
        self.assertIn("read the settings", game.part("helpers").problems)
        standins.ERRORS.clear()

    # --- 19 and the small ones
    def test_a_click_counts_at_once(self) -> None:
        game = self.window("weather")
        for wait in (0.05, 0.3, 0.55, 0.8):
            game.run(wait)
            asked = len(game.sky.log)
            look = "look.rain" if game.director.look != "rain" else "look.foggy"
            button = next(b for b in game.package.window.buttons if b.label == game.word(look))
            game.point(button).checked = True
            game.run(0.25)
            self.assertGreater(len(game.sky.log), asked, wait)

    def test_removed_while_it_is_switched_off(self) -> None:
        game = self.game(time=0.3)
        begun = game._now
        game.do(lambda: game.director.set_hour(23.0), 5)
        game.mod.disable()
        game.run(60)
        game.package.take_out()
        game.run(2)
        self.assertAlmostEqual(game.sky.now, 0.3 + (game._now - begun + 2) / se.DAY, delta=0.002)

    def test_world_logic_and_the_weather_of_a_region(self) -> None:
        game = self.game()
        game.settings.world_logic.value = False
        game.do(lambda: game.director.choose("snow", "desert"))
        question = game.director.rules.logic(True)
        self.assertEqual(len(question.changes), 1)
        self.assertIn(game.word("look.snow"), question.changes[0].text)

    def test_a_story_keeps_its_slow_time_after_a_restart(self) -> None:
        game = self.game()
        d = game.director
        game.do(lambda: d.tell("the_long_night"), 1)
        d.teller._enter("deeper", d.played)       # time stands still in this part
        self.assertTrue(d.teller.time.stop)
        d.save(True)
        game = self.game(saved=dict(se.SAVED))
        d = game.director
        self.assertTrue(d.teller.time.stop)
        d.teller._enter("crack", d.played)        # a goal is not reached twice
        d.save(True)
        self.assertIsNone(self.game(saved=dict(se.SAVED)).director.teller.time)

    def test_a_message_after_a_long_look_at_the_window(self) -> None:
        game = self.window()
        game.settings.messages.value = "Also stories"
        game.run(30)
        game.director.say("Something has happened", story=True)
        game.run(0.5)
        self.assertEqual(game.package.window._live["status"]().Text, "Something has happened")

    def test_every_heading_of_the_menu_is_translated(self) -> None:
        game = self.game(language="de")
        shown = [option for option in game.mod.options if not getattr(option, "is_hidden", False) and type(option).__name__ in ("GroupedOption", "NestedOption")]
        self.assertEqual([option.display_name for option in shown], ["Weather & Time Ultra", game.word("remove")])

    def test_a_save_within_a_save(self) -> None:
        game = self.game()
        mod, plain = game.mod, se.SavedMod.save_settings
        with mock.patch.object(se.SavedMod, "save_settings", lambda own: (own.save_settings.__func__(own) if own.settings_file.suffix == ".new" else None, plain(own))[1]):
            mod.save_settings()
        self.assertEqual(mod.settings_file.name, "weather_time_ultra.json")

    def test_the_release_script_asks_the_right_repository(self) -> None:
        text = (se.ROOT / "pack" / "release.py").read_text(encoding="utf-8")
        self.assertEqual(text.count('"gh", "release"'), 1, "every call goes through gh(), which names the repository")
        done = subprocess.run([sys.executable, "-I", str(se.ROOT / "pack" / "release.py"), "--help"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
