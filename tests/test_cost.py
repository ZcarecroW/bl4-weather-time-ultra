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
                self.assertLess(bill.average, 0.014, bill.names)
                self.assertLess(bill.worst, 0.2, bill.names)
                self.assertNotIn("build", bill.a_second)
                self.assertNotIn("struct Key", bill.names, "the words for the keys are made once")

    def test_and_half_of_that_once_the_window_was_opened_with_its_key(self) -> None:
        """Then the keys of the SDK work here, and the mod need not ask for that key all the time."""
        for state in ("nothing chosen", "a weather chosen", "own speed"):
            with self.subTest(state=state):
                game = cost.in_state(state)
                game.press("F2")
                game.run(0.5, cost.FRAME)
                game.tap("Escape")
                game.run(1.0, cost.FRAME)
                self.assertFalse(game.package.window.is_open)
                bill = cost.Bill(game, 5.0)
                self.assertLess(bill.average, 0.011, bill.names)
                self.assertLess(bill.worst, 0.2, bill.names)

    def test_many_zones_cost_nothing_while_they_stay(self) -> None:
        """The simulated world has three of them, the real one may have thirty."""
        game = cost.in_state("nothing chosen")
        few = cost.Bill(game, 5.0)
        game.zones += [cost.session.Zone("TimeOfDayVolume", game.sky, cost.session.SNOW, (9000.0 + 10 * i, 1.0)) for i in range(40)]
        game.run(2.0, cost.FRAME)
        many = cost.Bill(game, 40.0)              # so long that each of them is asked once more
        self.assertLess(many.worst, few.worst + 0.2, many.names)
        self.assertLess(many.average, few.average + 0.002, many.names)

    def test_snow_that_settles(self) -> None:
        """Two looks at the ground a second as long as nothing happens. While snow comes and settles, and only then, a few more, on friends' PCs as well."""
        for guest in (False, True):
            with self.subTest(guest=guest):
                game = cost.start(saved={"World logic": False, "Weather stories": False})
                game.run(40.0, 0.05)
                calm = cost.Bill(game, 10.0)
                self.assertLess(calm.names["call GetVectorParameterValue"], 2.2, calm.names)                # a second
                self.assertNotIn("call SetVectorParameterValue", calm.names)
                if guest:
                    game.sky.authority = False
                    game.run(3.0, cost.FRAME)
                    game.sky._show(game.under_foot[0], "Global_Snow", 20.0)
                else:
                    game.do(lambda game=game: game.director.choose("whiteout"), 0.1)
                game.run(12.0, cost.FRAME)
                comes = cost.Bill(game, 6.0)
                self.assertLess(comes.average, 0.03, comes.names)
                game.run(4.0, cost.FRAME)
                settles = cost.Bill(game, 20.0)
                self.assertGreater(settles.names["call SetVectorParameterValue"], 4.0)
                self.assertLess(settles.names["call SetVectorParameterValue"], 5.5)
                self.assertLess(settles.average, calm.average + 0.006, settles.names)
                self.assertLess(settles.worst, 0.25)
                game.run(40.0, 0.05)
                lies = cost.Bill(game, 10.0)
                self.assertLess(lies.average, calm.average + 0.001, lies.names)
                self.assertNotIn("call SetVectorParameterValue", lies.names)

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
                game = cost.in_state(f"window open: {tab}")
                bill = cost.Bill(game, 3.0)
                self.assertLess(bill.average, 0.3, bill.names)
                self.assertLess(bill.worst, 0.8, bill.names)
                self.assertLess(bill.names["call IsInputKeyDown"], 19 * 34, "19 keys, 30 times a second")
                game.package.window.buttons[-1].widget().hovered = True      # the mouse stays on one button, and one reads
                game.run(1.0, cost.FRAME)
                rests = cost.Bill(game, 3.0)
                self.assertLess(rests.average, 0.2, rests.names)
                self.assertLess(rests.names["call IsHovered"], 70, "only the one that is lit")

    def test_the_largest_page(self) -> None:
        """All combinations in the lottery: 270 fields, two thirds of them only to be read. Nobody asks those whether they were clicked."""
        game = cost.in_state("window open: lottery")
        window = game.package.window
        window.tickets_of = "combo"
        window._draw(game.pc)
        game.run(2.0, cost.FRAME)
        self.assertGreater(len(window.buttons), 250)
        bill = cost.Bill(game, 3.0)
        self.assertLess(bill.average, 0.7, bill.names)
        self.assertLess(bill.worst, 1.0, bill.names)
        self.assertLess(bill.names["call IsChecked"], bill.names["call IsHovered"] / 2)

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
        game.point(settings).checked = True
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
