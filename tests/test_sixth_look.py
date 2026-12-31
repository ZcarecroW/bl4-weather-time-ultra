"""What a second reader found in 0.17.0 before it was published, each with its proof.   python -I tests/test_sixth_look.py [plays] [first seed]

Findings about the weather file are in test_pack.py, those about the settings file in test_carry_over.py."""

import random
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

PLAYS, FIRST = 25, 1700


class SixthLook(unittest.TestCase):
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

    @staticmethod
    def stains(game: se.Session, seconds: float, dirty: list[str]) -> list[tuple[str, str]]:
        """Runs the game and says when a weather of the game itself stays in the host's picture while the colours of a new one are still in it. Those
        colours belong to no region: the last weather that has stated them counts, and each weather of the file states all of them. ``dirty``: the
        one whose colours are there. (For some seconds it may happen: when the clock jumps, the game draws a weather of its own.)"""
        leaves, found, since = game.part("catalog").LEAVES_TRACES, [], 0
        for _ in range(round(seconds * 2)):
            game.run(0.5, 0.1)
            plain = ""
            for layer, share in game.sky.mix.get(game.director.place[1], {}).items():
                if layer in leaves and share > 0.3:
                    dirty[:] = [layer]
                elif layer.startswith("WTU_") and layer not in leaves and share > 0.95:
                    dirty.clear()
                elif layer and not layer.startswith("WTU_") and share > 0.6:
                    plain = layer
            since = since + 1 if plain and dirty else 0
            if since == 40:
                found.append((dirty[0], plain))
        return found

    # --- colours that stay
    def test_the_neutral_weather_waits_for_the_one_that_is_arriving(self) -> None:
        for wait in (0.5, 2, 8, 14, 19, 26):
            for look in ("rain", "clear"):
                game, dirty = self.game(guests=1), []
                found = []
                game.director.wishes.append(lambda game=game: game.director.choose("noir"))
                found += self.stains(game, wait, dirty)
                game.director.wishes.append(lambda game=game, look=look: game.director.choose(look))
                found += self.stains(game, 90, dirty)
                self.assertEqual((found, dirty), ([], []), (wait, look))
                self.assertEqual(game.sky.weather[se.GRASS], {"rain": "G_Rain_Medium", "clear": "G_Clear"}[look])

    def test_a_combination_that_nobody_waits_for(self) -> None:
        for first, second in ((14, 0.5), (14, 3), (19, 0.5), (25, 6)):
            game, dirty = self.game(), []
            found = []
            for look, wait in (("noir", first), ("midnight_snow", second), ("rain", 80)):
                game.director.wishes.append(lambda game=game, look=look: game.director.choose(look))
                found += self.stains(game, wait, dirty)
            self.assertEqual((found, dirty), ([], []), (first, second))

    def test_a_new_weather_that_becomes_one_of_the_game(self) -> None:
        """Vaporwave lies over another base sky for friends; sleet is plain rain in the grassland, says the world logic."""
        likeness = self.game(guests=1).part("likeness").LIKENESS
        over = next(name for name, row in likeness.items() if "@" in row.split()[0] and name in ("crimson_aurora", "aurora", "vaporwave", "nebula", "red_giant", "elpis_glow"))
        game, dirty = self.game(guests=1), []
        found = []
        for look, wait in ((over, 40), ("sleet", 90)):
            game.director.wishes.append(lambda look=look: game.director.choose(look))
            found += self.stains(game, wait, dirty)
        self.assertEqual((found, dirty), ([], []), over)

    def test_a_combination_brings_its_time_of_day_when_it_comes(self) -> None:
        """First the colours of the last weather go, then the sky changes, then the clock jumps: the game answers a jump with a weather of its own."""
        for wish, hour in (("", 0.0), ("noon", 12.0)):
            game = self.game()
            d = game.director
            game.do(lambda d=d: d.choose("noir"), 40)
            game.do(lambda d=d: d.choose("midnight_snow"), 3)
            self.assertGreater(abs(d.hour - 0.0), 1.0, "not yet")
            if wish:
                game.do(lambda d=d: d.set_hour(12.0), 1)                       # the player's own time wins
            game.run(60)
            self.assertLess(abs((d.hour - hour + 12) % 24 - 12), 0.5, wish)
            self.assertEqual({zone.base for zone in game.zones}, {"Return_From_Elpis"})

    def test_the_file_is_not_loaded(self) -> None:
        """Copied while the game runs: the neutral weather never comes either, and nothing waits for it for ever."""
        game = self.game()
        game.sky.layers -= {name.casefold() for name in se.new_layers()}
        game.do(lambda: game.director.choose("noir"), 60)
        game.do(lambda: game.director.choose("midnight_snow"), 90)
        self.assertEqual({zone.base for zone in game.zones}, {"Return_From_Elpis"})
        game.do(game.director.free, 90)
        self.assertEqual((game.sky.held, {zone.base for zone in game.zones}), (set(), {zone.StartLayer for zone in game.zones}))

    def test_many_quick_wishes(self) -> None:
        """Weathers, combinations and "the game decides" in any order and at any pace. In the end everything belongs to the game again."""
        for seed in range(int(PLAYS)):
            rng = random.Random(FIRST + seed)
            game, dirty = self.game(guests=rng.randint(0, 1), time=rng.random()), []
            game.settings.fade.value = rng.choice((2, 5, 20, 45))
            looks, found, story = list(game.part("catalog").LOOKS), [], []
            for _ in range(rng.randint(3, 6)):
                look, wait = rng.choice((*rng.choices(looks, k=3), "noir", "rain", "midnight_snow", "")), rng.choice((0.5, 1, 3, 8, 15, 30))
                game.director.wishes.append((lambda game=game, look=look: game.director.choose(look)) if look else game.director.let_go)
                story.append((look, wait))
                found += self.stains(game, wait, dirty)
            game.director.wishes.append(game.director.free)
            found += self.stains(game, 150, dirty)
            self.assertEqual(found, [], (seed, story, game.settings.fade.value))
            self.assertEqual((game.sky.held, {zone.base for zone in game.zones}), (set(), {zone.StartLayer for zone in game.zones}), (seed, story))
            self.assertFalse([layer for layer in game.sky.weather.values() if layer.startswith("WTU_")], (seed, story))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        PLAYS = int(sys.argv.pop(1))
        FIRST = int(sys.argv.pop(1)) if len(sys.argv) > 1 and sys.argv[1].isdigit() else FIRST
    unittest.main()
