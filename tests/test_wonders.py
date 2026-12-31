"""As long as stories rule the sky, it never looks like an ordinary day: in the stories, in the quiet stretches between them, and without those.

    python -I tests/test_wonders.py
"""

import random
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import session as se  # noqa: E402
import standins  # noqa: E402

sys.path.insert(0, str(se.ROOT / "pack"))
import recipes  # noqa: E402

CLIMATES = ("grass", "snow", "desert", "crater")
MAPS = {"tod_cowbell_p": "snow", "tod_banjo": "snow", "tod_harp_p": "desert", "tod_harmonica": "tropic", "tod_viola_p": "grass", "tod_city": "bare", "tod_raid2": "bare"}


def recipe_of(layer: str) -> Any:
    return next(recipe for recipe in recipes.ALL if recipe.name == layer)


def strange(layer: str, night: bool) -> float:
    """How far a sky is from an ordinary clear one, in the numbers of its recipe: colours, light, what falls, what shines. No matter of
    taste, only a lower limit: whoever stays below it is an ordinary sky with a tint."""
    recipe = recipe_of(layer)
    own = recipes.values_of(recipe)

    def value(name: str, usual: Any) -> Any:
        found = own[name] if name in recipe.values else usual
        return found[night] if isinstance(found, tuple) and len(found) == 2 else found

    def colour(name: str, usual: tuple[float, ...]) -> float:
        """The hue, whatever the brightness; and a third of the brightness."""
        now = value(name, usual)[:3]
        parts = [a / b for a, b in zip(now, usual)]
        middle = sum(parts) / 3
        return (max(parts) - min(parts)) / middle + abs(1 - middle) / 3

    found = colour("sky_tint", (0.3, 0.33, 0.42) if night else (0.96, 0.97, 1.0)) + 0.5 * colour("sky_scatter", (0.381, 0.507, 1.0) if night else (0.42, 0.5, 0.86))
    found += 0.6 * colour("fog_albedo", (200, 205, 215)) * min(1.0, value("fog", 0.02) / 0.06)
    if night:
        found += min(2.0, value("aurora", 0.3) / 5.0) + min(1.5, max(value("sky_sphere", 4.0) - 4.0, 0.0) / 4.0) + min(1.5, max(value("elpis", 2.0) - 2.0, 0.0) / 2.0)
        found += colour("moon_colour", (200, 214, 255))
        if value("elpis", 2.0) == 0.0:
            found += 1.0                          # no moon at all
    else:
        found += abs(value("sun_kelvin", 5500) - 5500) / 4000 + value("sun_shafts", 1.0) / 8.0 + (0.8 if value("sun_power", 5000.0) < 1000 else 0.0)
        dim = 25.0 / value("sun_power", 9000.0)   # what shines in the sky is as bright as by night, but the sun is not
        found += min(2.0, dim * value("aurora", 0.25)) + min(1.5, dim * max(value("sky_sphere", 2.12) - 2.12, 0.0) / 2.0) + (0.6 if "sun_low" in recipe.values else 0.0) + 2.0 * max(value("exposure", 0.23) - 0.23, 0.0)
    found += 3.0 * (1.0 - sum(value("saturation", (1, 1, 1))[:3]) / 3) + 2.0 * (sum(value("contrast", (1, 1, 1))[:3]) / 3 - 1.0)
    falls = {"snow": "snow_colour", "rain": "rain_colour", "sand": "sand_colour", "pollen": "pollen_colour"}
    return found + sum(0.8 for what, tint in falls.items() if value(what, 0.0) > 0.05 and tint in recipe.values) + min(1.0, value("dry_lightning", 0.0)) \
        + min(1.0, max(value("fog", 0.02) - 0.1, 0.0) * 4)


class WondersTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, **named: Any) -> se.Session:
        """Stories begin by themselves, as after installing."""
        quiet, minutes, seed = named.pop("quiet", True), named.pop("minutes", 17), named.pop("seed", 1)
        game = se.Session(self.tmp, **{"time": 0.4, **named})
        game.settings.quiet_on.value, game.settings.quiet.value = quiet, minutes
        game.director.rng.seed(seed)
        game.run(2)
        return game

    @staticmethod
    def places(wonders: Any, file: bool = True) -> list[Any]:
        return [wonders.Place(sky, climate, logic, file) for logic in (True, False)
                for sky, climate in (*((se_world, climate) for se_world in ("tod_world_p",) for climate in CLIMATES), *MAPS.items())]

    # --- the choice
    def test_the_lists(self) -> None:
        wonders, book, catalog = (self.game().part(name) for name in ("wonders", "story_book", "catalog"))
        for table in (wonders._GENTLE, wonders._BOLD, wonders._FOG, wonders._FALL, wonders._STORM, wonders._OWN):
            for key, text in table.items():
                names = [part.partition(":")[0] for part in text.split()]
                self.assertEqual(len(names), len(set(names)), key)
                self.assertLessEqual(set(names), set(catalog.LOOKS), key)
                self.assertFalse([name for name in names if catalog.LOOKS[name].layer in wonders.EVERYDAY], key)
        for table in (wonders._GENTLE, wonders._BOLD, wonders._FOG):
            for theme, text in table.items():     # after a storm the sky takes a breath, whatever it wears
                self.assertLessEqual({part.partition(":")[0] for part in text.split()}, book.MILD, theme)
        for name in ("pollen", "crystal_air", "nordic_light", "overcast", "faded_photo"):
            self.assertLessEqual({part.partition(":")[0] for part in wonders._OWN[name].split()}, book.MILD, name)

    def test_the_numbers_agree(self) -> None:
        """What is called special by day, by night or both is far from an ordinary sky in the numbers of the recipes, and more than the dull ones."""
        wonders, catalog = (self.game().part(name) for name in ("wonders", "catalog"))
        named = {part.partition(":")[0] for table in (wonders._GENTLE, wonders._BOLD, wonders._FOG) for text in table.values() for part in text.split()}
        weak = []
        for name in sorted(named):
            for part, night in ((wonders.DAY, False), (wonders.NIGHT, True)):
                other = wonders.NIGHT if part == wonders.DAY else wonders.DAY
                if name not in wonders._BY[other] and strange(catalog.LOOKS[name].layer, night) < 0.9:
                    weak.append((name, part, round(strange(catalog.LOOKS[name].layer, night), 2)))
        self.assertEqual(weak, [])

    def test_there_is_something_special_for_every_moment(self) -> None:
        """Every look and mood of the book, every theme, every place with the weather file, by day and by night."""
        wonders, book, stories = (self.game().part(name) for name in ("wonders", "story_book", "stories"))
        rng = random.Random(5)
        names = {name for story in book.BOOK.values() for beat in story.beats.values() for name, *_rest in stories.parse(beat.looks)} \
            | {name for text in book.PALETTES.values() for name, *_rest in stories.parse(text)} | {name for family in book.RELATIVES.values() for name in family}
        for place in self.places(wonders):
            for when in (wonders.DAY, wonders.NIGHT, wonders.BOTH):
                for theme in stories.THEMES:
                    for name in names:
                        for gentle in (True, False):
                            shown = wonders.special(name, theme, place, when, 12.0, rng, gentle)
                            self.assertFalse(wonders.ordinary(shown, place, when), (name, shown, theme, place, when))

    def test_not_the_same_again(self) -> None:
        wonders = self.game().part("wonders")
        rng, place = random.Random(2), wonders.Place("tod_world_p", "grass", True, True)
        for theme in ("nature", "dread", "cosmic", "madness"):
            for when in (wonders.DAY, wonders.NIGHT):
                before, seen = "", set()
                for _ in range(150):
                    look = wonders.special("calm", theme, place, when, 12.0, rng, True, before)
                    self.assertNotEqual(look, before)
                    seen.add(look)
                    before = look
                self.assertGreaterEqual(len(seen), 5, (theme, when))

    def test_snow_stays_snow(self) -> None:
        wonders, catalog = (self.game().part(name) for name in ("wonders", "catalog"))
        rng, place = random.Random(3), wonders.Place("tod_world_p", "snow", True, True)
        for name in ("heavy_snow", "fall3"):
            carriers = {recipe_of(catalog.LOOKS[wonders.special(name, "nature", place, "day", 12.0, rng)].layer).carrier for _ in range(60)}
            self.assertIn("snow", carriers)
            self.assertTrue(name != "heavy_snow" or carriers == {"snow"}, carriers)

    def test_without_the_file(self) -> None:
        """The combinations of the open world, each near its hour, and never one that is at home where the host stands."""
        wonders, catalog = (self.game().part(name) for name in ("wonders", "catalog"))
        rng = random.Random(4)
        for climate in CLIMATES:
            place = wonders.Place("tod_world_p", climate, True, False)
            for hour in range(24):
                looks = {wonders.special("calm", "nature", place, "day", float(hour), rng) for _ in range(40)}
                self.assertTrue(all(catalog.LOOKS[look].base and catalog.LOOKS[look].layer not in wonders._GRIM for look in looks), (climate, hour, looks))
                self.assertFalse([look for look in looks if wonders.ordinary(look, place, "day")])
                self.assertTrue(all(catalog.LOOKS[look].hour is None or abs((catalog.LOOKS[look].hour - hour + 12) % 24 - 12) <= 2.5 for look in looks))
        nothing = wonders.Place("tod_harp_p", "desert", True, False)
        self.assertEqual(wonders.special("calm", "nature", nothing, "day", 12.0, rng), "calm", "that map has nothing else: the weather stays as it is")

    # --- whole evenings
    def evening(self, game: se.Session, minutes: float) -> dict[str, Any]:
        d, wonders, day = game.director, game.part("wonders"), game.part("daytime")
        seen: dict[str, Any] = {"seconds": 0, "everyday": 0, "dull": 0, "between": 0, "neutral": 0, "looks": [], "after": []}
        for _ in range(round(minutes * 30)):
            game.run(2, 0.1)
            here = game.sky.weather.get(d.place[1], "")
            own = not game.director.world.base
            seen["seconds"] += 2
            washes = here == "WTU_Neutral"        # seven seconds that take colours out of the world before a weather of the game follows
            seen["neutral"] += 2 * washes
            seen["everyday"] += 2 * (here in wonders.EVERYDAY and own and not washes or not d.ruling)
            seen["dull"] += 2 * wonders.ordinary(d.ruling, d._spot, "night" if day.is_night(game.sky.now) else "day")
            seen["between"] += 2 * (not d.teller.telling)
            if not seen["looks"] or seen["looks"][-1] != d.ruling:
                seen["looks"].append(d.ruling)
        return seen

    def test_an_evening(self) -> None:
        """Never an everyday weather. At sunset it may take a minute until a sky of the day has given way."""
        for seed, (sky, x, file, quiet) in enumerate((("ToD_World_P", 0.0, True, True), ("ToD_World_P", 1000.0, True, False), ("ToD_World_P", 2000.0, True, True),
                                                      ("ToD_World_P", 0.0, False, True), ("ToD_Cowbell_P", 0.0, True, True), ("ToD_Viola_P", 0.0, True, False))):
            with self.subTest(sky=sky, x=x, file=file, quiet=quiet):
                game = self.game(sky=sky, file=file, quiet=quiet, seed=seed, time=0.2 * seed, minutes=8)
                game.stand(x)
                game.run(90)
                seen = self.evening(game, 45)
                self.assertEqual(seen["everyday"], 0, seen["looks"])
                self.assertLess(seen["neutral"] / seen["seconds"], 0.02, seen["looks"])
                self.assertLess(seen["dull"] / seen["seconds"], 0.05, seen["looks"])
                self.assertGreater(len(set(seen["looks"])), 6)
                self.assertTrue(seen["between"] > 300 if quiet else seen["between"] == 0, seen["between"])
                self.assertLess(game.sky.worst_leap, 0.1, "softly, also from a story into the quiet stretch and back")

    def test_the_sun_goes_down(self) -> None:
        """A sky of the day gives way to one of the night, in a quiet stretch and in a story, softly and only once."""
        for story in (False, True):
            game = self.game(minutes=90, time=game_time(17.5))
            d = game.director
            if story:
                game.do(lambda d=d: d.tell("a_grey_day"), 40)
                d.teller._until = d.told + 3000
                d.teller.look = "golden_hour"
            else:
                d.lull, d._lull_until = "golden_hour", d.told + 3000
            game.arrive()
            self.assertEqual(d.ruling, "golden_hour")
            d.set_hour(22.0)
            game.run(120, 0.1)
            self.assertNotEqual(d.ruling, "golden_hour")
            self.assertFalse(game.part("wonders").ordinary(d.ruling, d._spot, "night"))
            look = d.ruling
            game.run(130, 0.1)
            self.assertEqual(d.ruling, look, "and that one stays")

    def test_into_another_region(self) -> None:
        game = self.game(minutes=90)
        d = game.director
        d.lull, d._lull_until = "western", d.told + 3000                     # in the grass it is an Indian summer, by day only
        d.set_hour(22.0)
        game.run(150, 0.1)
        for x in (0.0, 1000.0, 2000.0, 0.0):
            game.stand(x)
            game.run(100, 0.1)
            self.assertNotIn(game.sky.weather[d.place[1]], game.part("wonders").EVERYDAY)

    # --- the switch
    def test_without_quiet_stretches_story_follows_story(self) -> None:
        game = self.game(quiet=False)
        d = game.director
        self.assertTrue(d.teller.telling)
        for _ in range(4):
            before = d.teller.story.name
            d.teller._until = d.told
            d.teller._since = d.told - 3600       # it has been told long enough: this is its end
            game.run(1.1)
            self.assertTrue(d.teller.telling)
            self.assertNotEqual(d.teller.story.name, before)
            self.assertNotIn("", [d.ruling])

    def test_switched_off_and_on_in_the_middle(self) -> None:
        game = self.game()
        s, d = game.settings, game.director
        self.assertTrue(d.quiet)
        game.press("F2")
        game.run(0.5)
        game.click("tab.stories")
        game.run(0.5)
        game.click(f"{game.word('stories.rest')}: {game.word('on')}")
        game.run(1.5)
        self.assertFalse(s.quiet_on.value)
        self.assertTrue(d.teller.telling, "the rest is over at once")
        self.assertFalse([b for b in game.package.window.buttons if b.label in ("+", "-") and b.centre[0] > 1000 and b.action is not None], "minutes of nothing")
        game.click(f"{game.word('stories.rest')}: {game.word('off')}")
        game.click("stories.end")
        game.run(1.5)
        self.assertTrue(d.quiet)
        self.assertIn(d.name(d.lull), d.status())
        self.assertEqual(d.who_weather()[d.deciding()][0], "who.story")

    def test_storm_after_storm_only_without_them(self) -> None:
        stories, book = (self.game().part(name) for name in ("stories", "story_book"))
        for rests in (True, False):
            pairs = []
            for story in book.BOOK.values():
                for seed in range(3):
                    teller = stories.Teller(book.BOOK, random.Random(seed), book.RELATIVES, book.PALETTES, book.STRONG, book.MILD, book.RARE, rests=rests)
                    teller.begin(story, 0.0)
                    now, last = 0.0, teller.drawn
                    while teller.telling:
                        now += 2
                        teller.step(now)
                        if teller.drawn != last:
                            pairs.append((last, teller.drawn))
                            last = teller.drawn
                    self.assertLess(now, 65 * 60)
            storms = [pair for pair in pairs if pair[0] in book.STRONG and pair[1] in book.STRONG]
            self.assertEqual(bool(storms), not rests)

    def test_the_lottery_draws_in_the_quiet_stretches(self) -> None:
        game = self.game()
        s, d = game.settings, game.director
        d.rules.lottery(True).answer()
        game.run(2)
        self.assertEqual((d.ruling, d.lull), (d.lottery.current, ""))
        question = d.rules.quiet(False)
        self.assertEqual([change.text for change in question.changes], [game.word("change.lottery_no_gap")])
        question.answer()
        game.run(2)
        self.assertEqual((s.lottery_on.value, d.teller.telling), (False, True))
        question = d.rules.lottery(True)
        self.assertEqual([change.text for change in question.changes], [game.word("change.quiet_on")])
        question.answer()
        self.assertEqual((s.lottery_on.value, s.quiet_on.value), (True, True))

    def test_the_game_decides_means_the_game(self) -> None:
        game = self.game()
        s, d = game.settings, game.director
        question = d.rules.free()
        self.assertEqual([change.text for change in question.changes], [game.word("change.stories_off")])
        self.assertIsNone(question.other)
        question.answer()
        game.run(60)
        self.assertEqual((d.ruling, s.stories_on.value, game.sky.held), ("", False, set()))
        s.stories_on.value = True
        game.do(lambda: d.choose("rain"), 3)
        words, act = d.rules.free().other
        self.assertEqual(words, game.word("other.stories_stay"))
        act()
        game.run(3)
        self.assertEqual((d.mode, s.stories_on.value, d.quiet), ("free", True, True))

    def test_no_story_is_on(self) -> None:
        """Then nothing begins by itself, and there is no quiet stretch between nothing and nothing."""
        game = self.game()
        game.settings.silence(game.part("story_book").BOOK)
        game.run(60)
        self.assertEqual((game.director.ruling, game.sky.held), ("", set()))

    # --- everything around it
    def test_a_story_goes_on_with_the_same_sky_after_a_restart(self) -> None:
        for seed in range(6):
            game = self.game(quiet=False, seed=seed)
            game.run(60)
            d = game.director
            before = d.teller.story.name, d.teller.beat, d.teller.look, d.teller.drawn
            game.pc.Pawn = None
            game.run(1.5)
            game = se.Session(self.tmp, saved=dict(se.SAVED), time=0.4)
            game.run(1.2)
            d = game.director
            self.assertEqual((d.teller.story.name, d.teller.beat, d.teller.look, d.teller.drawn), before)

    def test_friends(self) -> None:
        """With the file they see the same, without it the closest weather of the game."""
        game = self.game(guests=2)
        game.guests[0].layers |= {name.casefold() for name in se.new_layers()}
        game.run(90)
        for _ in range(3):
            game.director._lull_until = 0.0
            game.run(80)
            here = game.sky.weather[se.GRASS]
            self.assertTrue(here.startswith("WTU_"))
            self.assertEqual(game.guests[0].weather[se.GRASS], here)
            self.assertEqual(game.guests[1].weather[se.GRASS], game.director._wanted(game.director.world.regions()[0]).plain)

    def test_the_combination_that_lies_over_the_world_is_not_its_home(self) -> None:
        """Without the file: under the sky of the crater the grassland is still a grassland."""
        game = self.game(file=False, minutes=90)
        d = game.director
        d.lull, d._lull_until = "burning_evening", d.told + 3000
        game.run(200, 0.1)
        self.assertEqual((d.lull, d._spot.climate), ("burning_evening", "grass"))

    def test_nothing_in_a_hall(self) -> None:
        game = self.game(sky="ToD_Cowbell_P")
        self.assertTrue(game.director.quiet)
        game.swap("VotD_Vault")
        game.run(60)
        self.assertEqual(game.director.lull, "")
        self.assertNotIn("VotD_Vault", game.sky.held)


def game_time(hour: float) -> float:
    return {17.5: 0.6}[hour]


if __name__ == "__main__":
    unittest.main()
