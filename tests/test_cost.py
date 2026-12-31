"""The mod stays cheap: budgets for every state, counted in touches of the game (cost.py).   python -I tests/test_cost.py"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cost  # noqa: E402
import standins  # noqa: E402


class CostTest(unittest.TestCase):
    def tearDown(self) -> None:
        self.assertEqual(standins.ERRORS, [])

    def test_playing_costs_next_to_nothing(self) -> None:
        for state in ("nothing chosen", "a weather chosen", "time frozen", "own speed", "alone", "alone, own speed"):
            with self.subTest(state=state):
                bill = cost.Bill(cost.in_state(state), 5.0)
                self.assertLess(bill.average, 0.03, bill.names)
                self.assertLess(bill.worst, 0.5, bill.names)
                self.assertNotIn("build", bill.a_second)
                self.assertNotIn("struct Key", bill.names, "the words for the keys are made once")

    def test_a_pause_costs_even_less(self) -> None:
        game = cost.in_state("alone, own speed")
        playing = cost.Bill(game, 5.0).average
        game.paused = True
        game.run(1.0, cost.FRAME)
        before = sum(cost.PRICE[kind] * number for kind, number in cost.COUNTS.items())
        game.pause(5.0, cost.FRAME)
        paused = (sum(cost.PRICE[kind] * number for kind, number in cost.COUNTS.items()) - before) / 1000.0 / (5.0 / cost.FRAME)
        self.assertLess(paused, playing)

    def test_an_open_window_asks_only_a_share_of_its_buttons(self) -> None:
        for tab in ("start", "weather", "stories", "lottery", "time", "settings"):
            with self.subTest(tab=tab):
                bill = cost.Bill(cost.in_state(f"window open: {tab}"), 5.0)
                self.assertLess(bill.average, 0.5, bill.names)
                self.assertLess(bill.worst, 1.0, bill.names)
                self.assertLess(bill.names["call IsInputKeyDown"], 19 * 34, "19 keys, 30 times a second")

    def test_building_is_spread_over_frames(self) -> None:
        game = cost.in_state("nothing chosen")
        window = game.package.window
        window.tab, window.tickets_of = "lottery", "combo"                      # the largest: more than 700 widgets
        game.package.open_the_window()
        self.assertTrue(window.overlay.busy)
        self.assertFalse(window.overlay.sheets["lottery"].shown, "not shown in halves")
        bill = cost.Bill(game, 1.0)
        self.assertLess(bill.worst, 1000 * window.overlay.PER_FRAME + 1.0)
        self.assertFalse(window.overlay.busy)
        self.assertTrue(window.overlay.sheets["lottery"].shown)

    def test_a_click_builds_nothing_and_going_back_neither(self) -> None:
        game = cost.in_state("window open: weather")
        for page in ("tab.stories", "tab.weather"):
            game.click(page)
            game.run(0.5)
        for label in ("tab.stories", "tab.weather", "look.heavy_rain", "freeze", "tab.stories", "tab.weather"):
            built, before = cost.COUNTS["build"], sum(cost.COUNTS.values())
            game.click(label)
            self.assertEqual(cost.COUNTS["build"], built, label)
            self.assertLess(sum(cost.COUNTS.values()) - before, 900, label)
        before = sum(cost.COUNTS.values())
        game.package.window._do(game.pc, lambda: None, game._now)
        self.assertLess(sum(cost.COUNTS.values()) - before, 20, "nothing changed, so nearly nothing is said")

    def test_the_old_tab_stays_until_the_new_one_is_complete(self) -> None:
        game = cost.in_state("window open: weather")
        window = game.package.window
        window.tab, window.tickets_of = "lottery", "combo"
        window._draw(game.pc)
        steps = 0
        while window.overlay.busy:
            self.assertEqual([name for name, sheet in window.overlay.sheets.items() if sheet.shown], ["frame", "weather"])
            game.run(cost.FRAME, cost.FRAME)
            steps += 1
        self.assertGreater(steps, 5)
        self.assertEqual([name for name, sheet in window.overlay.sheets.items() if sheet.shown], ["frame", "lottery"])

    def test_the_sun_does_not_jump_when_the_window_is_opened_again(self) -> None:
        """A new slider stands at 0 until it is told the time: that is not the player pulling it."""
        game = cost.in_state("window open: weather")
        for _ in range(3):
            game.package.window.close()
            game.run(0.5, cost.FRAME)
            before = game.sky.now
            game.package.open_the_window()
            game.run(1.5, cost.FRAME)
            self.assertAlmostEqual(game.sky.now, before, delta=0.001)

    def test_a_click_while_the_tab_is_being_built_is_not_lost(self) -> None:
        game = cost.in_state("window open: weather")
        window = game.package.window
        game.click("tab.lottery")
        self.assertTrue(window.overlay.busy or window.overlay.sheets["lottery"].shown)
        settings = next(b for b in window.buttons if b.label == game.word("tab.settings"))
        settings.widget().checked = True
        game.run(1.0, cost.FRAME)
        self.assertEqual(window.tab, "settings")
        self.assertEqual([name for name, sheet in window.overlay.sheets.items() if sheet.shown], ["frame", "settings"])

    def test_closing_while_it_is_being_built(self) -> None:
        game = cost.in_state("nothing chosen")
        game.package.window.tab = "lottery"
        game.package.open_the_window()
        game.package.window.close()
        game.run(0.5)
        self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False))
        self.assertEqual([w for w in game.widgets if w.in_view], [])


if __name__ == "__main__":
    unittest.main()
