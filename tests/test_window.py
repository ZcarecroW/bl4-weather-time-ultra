"""The window: every tab in both languages, clicks, keys, and that the game gets its input back.   python -I tests/test_window.py"""

import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

TABS = {"en": ("WEATHER", "STORIES", "LOTTERY", "TIME", "SETTINGS"), "de": ("WETTER", "GESCHICHTEN", "LOTTERIE", "ZEIT", "EINSTELLUNGEN")}


def width(text: str, pixels: float) -> float:
    """Generous estimate for the engine's default font (Roboto): capitals are wider."""
    return sum(0.68 if c.isupper() or c in "WMwm%" else 0.30 if c in " .,:;ilj|'!()-" else 0.56 for c in text) * pixels


class WindowTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def tearDown(self) -> None:
        self.assertEqual(standins.ERRORS, [])

    def open(self, **named) -> se.Session:
        game = se.Session(self.tmp, **named)
        game.settings.stories_on.value = False
        game.run(1.5)
        game.press("F2")
        game.run(0.1)
        self.assertTrue(game.package.window.is_open)
        return game

    def input_is_back(self, game: se.Session) -> None:
        self.assertFalse(game.package.window.is_open)
        self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False))

    def test_texts_fit_and_nothing_overlaps(self) -> None:
        for language, tabs in TABS.items():
            for file in (True, False):
                game = self.open(language=language, file=file)
                for tab in tabs:
                    game.click(tab)
                    items = se.drawn(game)
                    for item in items:
                        self.assertGreaterEqual(item.x, 0)
                        self.assertLessEqual(item.y + item.h, 1080, (tab, item.text))
                        if item.text:
                            self.assertLessEqual(width(item.text, item.font * 4 / 3), item.w, (language, tab, item.text))
                    inside = [i for i in items if i.cls in ("Button", "CheckBox") and i.w < 1900]
                    for n, a in enumerate(inside):
                        self.assertLessEqual(a.x + a.w, 260 + 1400, tab)
                        self.assertLessEqual(a.y + a.h, 84 + 912 - 36, tab)
                        for b in inside[n + 1:]:
                            apart = a.x + a.w <= b.x + 0.01 or b.x + b.w <= a.x + 0.01 or a.y + a.h <= b.y + 0.01 or b.y + b.h <= a.y + 0.01
                            self.assertTrue(apart, (tab, a, b))

    def looks_like_new(self, game: se.Session, why: object) -> None:
        """Closes the window, opens a new one and compares every widget on the screen."""
        window = game.package.window
        window._said = ""
        window._refresh()

        def look() -> list[tuple]:
            window._light(None, game._now)
            return sorted((i.cls, i.z, round(i.x, 2), round(i.y, 2), i.w, i.h, i.text, i.font if i.text else 0,
                           tuple(round(v, 4) for v in vars(i.tint).values()) if i.tint is not None else ()) for i in se.drawn(game)
                          if i.z != 6)                    # the marker follows the sun

        stayed = look()
        window.close()
        window.open(game.pc, game._now)
        window._draw(game.pc)
        self.assertEqual(stayed, look(), why)

    def test_a_window_that_stayed_looks_like_a_new_one(self) -> None:
        """The widgets are used again and again and only told what changed: after any number of clicks nothing old may be left over."""
        for seed in range(8):
            with self.subTest(seed=seed):
                rng = random.Random(seed)
                game = self.open(guests=1, time=0.4)
                window = game.package.window
                game.click("FREEZE")
                for _ in range(25):
                    button = rng.choice([b for b in window.buttons if b.action is not None and b.label not in ("CLOSE", "SCHLIESSEN")])
                    window._do(game.pc, button.action, game._now)
                    if not window.is_open:        # REMOVE THE MOD, twice
                        break
                if window.is_open:
                    game.run(3)
                    self.looks_like_new(game, seed)

    def test_buttons_that_go_and_come_back(self) -> None:
        """Without tickets there is nothing to take away: 58 buttons go, and come back with the defaults."""
        game = self.open(time=0.4)
        window = game.package.window
        game.click("LOTTERY")
        before = len(window.buttons)
        game.click("All to 0")
        self.assertLess(len(window.buttons), before)
        self.looks_like_new(game, "gone")
        for label in ("Reset", "All to 0", "Reset"):                # there, gone and there again in one and the same window
            game.click(label)
        self.assertEqual(len(window.buttons), before)
        self.looks_like_new(game, "back again")

    def test_tiles_follow_what_happens_without_a_click(self) -> None:
        game = self.open()
        window = game.package.window

        def lit() -> set[str]:
            return {b.label for b in window.buttons if b.fill == game.part("window").AMBER}

        self.assertNotIn("Aurora", lit())
        game.director.choose("aurora")            # as a story or a key would do it
        game.run(0.5)
        self.assertIn(game.director.name("aurora"), lit())

    def test_weather_by_click(self) -> None:
        game = self.open(guests=1)
        game.click("Heavy rain")
        game.run(1)
        self.assertEqual(game.guests[0].weather[se.GRASS], "G_Rain_Heavy")
        self.assertIn("Heavy rain", game.package.window._live["status"]().Text)
        self.assertEqual([w for w in game.widgets if w.in_view], [game.package.window.overlay.root], "no second message behind the window")
        game.click("Carcadia Burn")
        game.click("Sandstorm")
        game.run(1)
        self.assertEqual((game.sky.weather[se.GRASS], game.sky.weather[se.BURN]), ("G_Rain_Heavy", "S_Dust_Heavy"))
        game.click("Game's own weather")
        game.run(3)
        self.assertEqual(set(game.sky.weather.values()), {""})

    def test_time_by_click(self) -> None:
        game = self.open(guests=1)
        game.click("FREEZE")
        self.assertTrue(game.settings.freeze.value)
        game.click("FROZEN")
        self.assertFalse(game.settings.freeze.value)
        before = game.director.hour
        rewind = next(b for b in game.package.window.buttons if b.hold == -1).widget()
        rewind.pressed = True
        game.run(2)
        rewind.pressed = False
        game.run(1)
        self.assertAlmostEqual(before - game.director.hour, 3, delta=0.5)
        game.click("TIME")
        game.click("Midnight")
        game.run(1)
        self.assertAlmostEqual((game.director.hour + 12) % 24, 12, delta=0.1)
        game.click("Own speed")
        self.assertEqual(game.settings.clock.value, "Own speed")

    def test_stories_lottery_settings_by_click(self) -> None:
        game = self.open()
        game.click("STORIES")
        game.click("Gold Rush")
        self.assertEqual(game.director.teller.story.name, "gold_rush")
        game.click("End the story")
        self.assertFalse(game.director.teller.telling)
        game.click("Rare")
        self.assertEqual(game.settings.quiet.value, 50)
        game.click("LOTTERY")
        game.click("All to 0")
        self.assertEqual(game.settings.ticket_counts(), {})
        plus = [b for b in game.package.window.buttons if b.label == "+"][2]
        plus.widget().checked = True
        game.run(0.25)
        self.assertEqual(game.settings.ticket_counts(), {"clear": 1})
        game.click("SETTINGS")
        game.click("Deutsch")
        game.click("WETTER")
        self.assertTrue(any(b.label == "Goldregen" for b in game.package.window.buttons))
        self.assertEqual(se.SAVED["Language"], "Deutsch")

    def test_input_goes_back(self) -> None:
        for way in ("button", "F2", "Escape", "Gamepad_FaceButton_Right", "idle", "disable"):
            with self.subTest(way=way):
                game = self.open()
                self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (1, 1, True))
                if way == "button":
                    game.click("CLOSE")
                elif way == "idle":
                    game.run(302, frame=0.5)
                elif way == "disable":
                    game.mod.disable()
                else:
                    game.tap(way)
                self.input_is_back(game)
                self.assertEqual(game.contexts, ["AddMappingContext", "RemoveMappingContext"])

    def test_closes_only_after_the_key_was_let_go(self) -> None:
        """Else the game sees the same Escape and opens its pause menu."""
        for key in ("Escape", "F2"):
            game = self.open()
            game.run(0.2)
            game.held.add(key)
            game.run(1.0)
            self.assertTrue(game.package.window.is_open)
            self.assertEqual(game.contexts, ["AddMappingContext"])
            game.held.clear()
            game.run(0.2)
            self.input_is_back(game)
            game.run(1.0)
            self.assertFalse(game.package.window.is_open, "and it stays closed")

    def test_the_key_that_opened_it_may_still_be_down(self) -> None:
        game = se.Session(self.tmp)
        game.run(1.5)
        game.held.add("F2")
        game.press("F2")
        game.run(1.0)
        self.assertTrue(game.package.window.is_open)
        game.held.clear()
        game.run(1.0)
        self.assertTrue(game.package.window.is_open)

    def test_opens_even_when_the_keybinds_of_the_sdk_are_dead(self) -> None:
        game = se.Session(self.tmp)
        game.run(1.5)
        game.tap("F2")
        self.assertTrue(game.package.window.is_open)
        game.tap("F2")
        self.input_is_back(game)
        game.pc.bShowMouseCursor = True           # a menu of the game is open
        game.tap("F2")
        self.assertFalse(game.package.window.is_open)

    def test_a_refusing_game_does_not_trap_the_player(self) -> None:
        """One step of closing fails: everything else is given back all the same."""
        game = self.open()

        def refuse(*_args) -> None:
            raise RuntimeError("no")

        game.package.window._block = refuse
        game.click("CLOSE")
        self.input_is_back(game)
        self.assertIn("free the keys", game.part("helpers").problems)
        self.assertEqual(len(standins.ERRORS), 1)
        standins.ERRORS.clear()

    def test_drag_the_sun(self) -> None:
        for frozen in (False, True):
            with self.subTest(frozen=frozen):
                game = self.open(guests=1, time=0.4)
                game.do(lambda: game.director.choose("rain"), 3)
                if frozen:
                    game.click("FREEZE")
                draws = game.sky.draws
                for step in range(40):
                    game.package.window._live["slider"]().value = 12 + step * 0.2
                    game.run(0.05)
                game.run(0.15)
                self.assertAlmostEqual(game.director.hour, 19.8, delta=0.1)
                self.assertAlmostEqual(game.guests[0].now, game.sky.now, delta=0.01)
                game.run(1)
                hour = game.director.hour
                game.run(60)
                self.assertEqual(game.sky.draws, draws, "pulling the sun draws no new weather")
                self.assertEqual(game.sky.bTimeOfDayPaused, frozen)
                self.assertAlmostEqual(game.director.hour - hour, 0 if frozen else 0.17, delta=0.08)

    def test_controller_and_arrow_keys(self) -> None:
        game = self.open(guests=1)
        window = game.package.window
        for key in ("Gamepad_DPad_Down", "Down", "Gamepad_DPad_Down"):
            game.tap(key)
        chosen = window._at_choice()
        self.assertIn(chosen.label, {game.director.name(look) for look in game.part("catalog").LOOKS})
        game.tap("Gamepad_FaceButton_Bottom")
        game.run(1)
        self.assertEqual(game.director.name(game.director.look), chosen.label)
        game.tap("Gamepad_RightShoulder")
        self.assertEqual(window.tab, "stories")
        game.tap("Gamepad_LeftShoulder")
        game.tap("Gamepad_LeftShoulder")
        self.assertEqual(window.tab, "settings")
        # every button of every tab can be reached
        for tab in ("weather", "stories", "lottery", "time", "settings"):
            window.tab = tab
            window._draw(game.pc)
            window._chosen = None
            game.tap("Down", 0.05)
            seen, waiting = set(), [window._at_choice().centre]
            while waiting:
                place = waiting.pop()
                if place in seen:
                    continue
                seen.add(place)
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    window._chosen = place
                    window._move(dx, dy, 0.0)
                    waiting.append(window._chosen)
            missing = [b.label for b in window.buttons if b.centre not in seen]
            self.assertEqual(missing, [], tab)

    def test_the_game_keeps_the_keyboard(self) -> None:
        """A widget with the focus would swallow the arrow keys and the D-pad: also after clicks, and after another program."""
        game = self.open(guests=1)
        window = game.package.window

        def moves(why: str) -> None:
            window._chosen = None
            game.tap("Down")
            first = window._chosen
            game.tap("Gamepad_DPad_Right")
            self.assertIsNotNone(first, why)
            self.assertNotEqual(first, window._chosen, why)

        moves("just opened")
        game.click("STORIES")
        moves("after a click")
        game.pc.bShowMouseCursor = False
        game.run(0.5)
        moves("after another program")
        for widget in (w for shown in game.widgets if shown.in_view for w in (shown, *shown.all_children())):
            self.assertFalse(getattr(widget, "bIsFocusable", False))
            if str(widget.Class.Name) in ("Button", "CheckBox", "Slider"):
                self.assertIs(widget.IsFocusable, False, widget.Class.Name)

    def test_hold_with_the_controller(self) -> None:
        game = self.open(time=0.4)
        window = game.package.window
        window._chosen = next(b.centre for b in window.buttons if b.hold == 1)
        before = game.director.hour
        game.tap("Gamepad_FaceButton_Bottom", 2.0)
        self.assertGreater(game.director.hour - before, 2)
        self.assertEqual(game.director.clock.scrub, 0)

    def test_the_cursor_comes_back_after_another_program(self) -> None:
        game = self.open()
        game.pc.bShowMouseCursor = False
        game.run(0.5)
        self.assertTrue(game.pc.bShowMouseCursor)

    def test_no_stretching(self) -> None:
        for width, height in ((3440, 1440), (1920, 1200), (5120, 1440), (1280, 720)):
            standins.Library.ANSWERS["GetViewportSize"] = se.Obj(X=float(width), Y=float(height))
            try:
                game = self.open()
                scale = min(width / 1920, height / 1080)
                boxes = [i for i in se.drawn(game) if i.cls == "Border"]
                panel = max(boxes, key=lambda i: i.w)
                self.assertAlmostEqual(panel.w / panel.h, 1400 / 912, places=3)
                self.assertAlmostEqual(panel.x + panel.w / 2, width / 2, places=1)
                self.assertAlmostEqual(panel.w, 1400 * scale, places=1)
                shield = max((i for i in se.drawn(game) if i.cls == "Button"), key=lambda i: i.w)
                self.assertEqual((shield.x, shield.y, shield.w, shield.h), (0, 0, width, height))
            finally:
                standins.Library.ANSWERS["GetViewportSize"] = se.Obj(X=1920.0, Y=1080.0)

    def test_first_start_and_report(self) -> None:
        game = se.Session(self.tmp, has_settings=False)
        self.assertTrue(game.mod.by_itself, "on without a visit to the mod menu")
        self.assertFalse(se.Session(self.tmp, has_settings=True).mod.by_itself, "later the player decides")
        game = se.Session(self.tmp, has_settings=False)
        game.run(2)
        shown = [i.text for i in se.drawn(game) if i.text]
        self.assertTrue(any("F2" in text for text in shown), shown)
        self.assertTrue(game.settings.greeted.value)
        rival = standins.keybind("their key", "F2", lambda: None)
        game.other_mods = [game.mod, se.Obj(name="Other Mod", is_enabled=True, keybinds=[rival]), se.Obj(name="Off", is_enabled=False, keybinds=[rival])]
        game.lines.clear()
        game.mod.commands[0].run()
        text = "\n".join(game.lines)
        for expected in ("host", "tod_world_p", "weather file: found", "key F2 is also used by: Other Mod", "no problems"):
            self.assertIn(expected, text)
        self.assertNotIn("Off", text.replace("Office", ""))

    def test_other_mod_menus_can_show_every_option(self) -> None:
        """Mod Settings (Nexus 388) leaves out a list with more than 64 choices and everything after the 100th row of a page."""
        game = se.Session(self.tmp)
        rows, waiting = 0, [(option, 1) for option in game.mod.options]
        while waiting:
            option, level = waiting.pop()
            if option.is_hidden or type(option).__name__ == "HiddenOption":
                continue
            rows += 1
            self.assertLessEqual(len(option.display_name), 80)
            self.assertLessEqual(len(option.description), 600)
            self.assertLessEqual(len(getattr(option, "choices", [])), 64, option.identifier)
            self.assertLessEqual(level, 4)
            waiting += [(child, level + 1) for child in getattr(option, "children", [])]
        self.assertLessEqual(rows + len(game.mod.keybinds) + 3, 100)

    def test_new_map_while_open(self) -> None:
        game = self.open()
        game.travel()
        game.run(1)
        self.assertFalse(game.package.window.is_open)
        self.assertEqual((game.pc.ignored_look, game.pc.bShowMouseCursor), (0, False))

    def test_not_for_guests(self) -> None:
        game = se.Session(self.tmp)
        game.sky.authority = False
        game.run(2)
        game.press("F2")
        game.run(0.2)
        self.assertFalse(game.package.window.is_open)

    def test_keys(self) -> None:
        game = se.Session(self.tmp)
        game.settings.stories_on.value = False
        game.run(1.5)
        for bind in game.mod.keybinds:
            if "(hold)" in bind.identifier:
                bind.callback(0)
                game.run(0.5)
                bind.callback(1)
            elif not bind.identifier.startswith("Open the window"):
                bind()
            game.run(1)
        self.assertEqual([b.identifier for b in game.mod.keybinds if b.key], ["Open the window"])


if __name__ == "__main__":
    unittest.main()
