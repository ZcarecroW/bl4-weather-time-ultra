"""The window: every tab in both languages, clicks, keys, and that the game gets its input back.   python -I tests/test_window.py"""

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
        game.press("F7")
        game.run(0.1)
        self.assertTrue(game.package.window.is_open)
        return game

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
                    inside = [i for i in items if i.cls == "Button" and i.w < 1900]
                    for n, a in enumerate(inside):
                        self.assertLessEqual(a.x + a.w, 260 + 1400, tab)
                        self.assertLessEqual(a.y + a.h, 84 + 912 - 36, tab)
                        for b in inside[n + 1:]:
                            apart = a.x + a.w <= b.x + 0.01 or b.x + b.w <= a.x + 0.01 or a.y + a.h <= b.y + 0.01 or b.y + b.h <= a.y + 0.01
                            self.assertTrue(apart, (tab, a, b))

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
        rewind.hovered = rewind.pressed = True
        game.run(2)
        rewind.pressed = False
        game.run(1)
        rewind.hovered = False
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
        plus.widget().hovered = plus.widget().pressed = True
        game.run(0.1)
        plus.widget().pressed = False
        game.run(0.1)
        self.assertEqual(game.settings.ticket_counts(), {"clear": 1})
        game.click("SETTINGS")
        game.click("Deutsch")
        game.click("WETTER")
        self.assertTrue(any(b.label == "Goldregen" for b in game.package.window.buttons))
        self.assertEqual(se.SAVED["Language"], "Deutsch")

    def test_input_goes_back(self) -> None:
        for way in ("button", "key", "escape", "idle", "disable"):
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
                    game.held.clear()
                    game.run(0.2)
                    game.held.add({"key": "F7", "escape": "Escape"}[way])
                    game.run(0.2)
                self.assertFalse(game.package.window.is_open)
                self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False))
                self.assertEqual(game.contexts, ["AddMappingContext", "RemoveMappingContext"])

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
        game.press("F7")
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
            elif bind.identifier != "Open the window":
                bind()
            game.run(1)
        self.assertEqual([b.identifier for b in game.mod.keybinds if b.key], ["Open the window"])


if __name__ == "__main__":
    unittest.main()
