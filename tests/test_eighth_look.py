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


if __name__ == "__main__":
    unittest.main()
