"""Clock, catalogue, stories, lottery without any game.   python -I tests/test_logic.py"""

import importlib
import random
import re
import sys
import tomllib
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "pack")]
package = types.ModuleType("weather_time_ultra")           # the logic without __init__.py, which needs the SDK
package.__path__ = [str(ROOT / "src" / "weather_time_ultra")]
sys.modules["weather_time_ultra"] = package
catalog, daytime, lottery, stories, story_book, texts = (importlib.import_module("weather_time_ultra." + name) for name in (
    "catalog", "daytime", "lottery", "stories", "story_book", "texts"))
import recipes  # noqa: E402


class Clock(unittest.TestCase):
    def test_hours(self) -> None:
        for i in range(2400):
            hour = i / 100
            self.assertAlmostEqual((daytime.hour_of(daytime.fraction_of(hour)) - hour + 12) % 24 - 12, 0, places=6)
        self.assertEqual(daytime.clock_text(daytime.fraction_of(21 + 40 / 60)), "21:40")
        self.assertTrue(daytime.is_night(daytime.fraction_of(23)) and not daytime.is_night(daytime.fraction_of(7)))

    def test_orders_stay_in_the_day(self) -> None:
        rng = random.Random(3)
        for _ in range(4000):
            clock = daytime.Clock(mode=rng.choice(("game", "freeze", "speed", "real", "loop")), day_speed=rng.choice((0, .1, 1, 60)),
                                  night_speed=rng.choice((0, 1, 5)), skip=rng.choice(("none", "night", "day")), loop_from=rng.uniform(0, 24),
                                  loop_to=rng.uniform(0, 24), scrub=rng.choice((0, 0, 0, 1, -1)))
            clock.story = rng.choice((None, daytime.StoryTime(goal=rng.random(), seconds=rng.choice((0, 5))), daytime.StoryTime(stop=True)))
            now = rng.random()
            for _step in range(5):
                order = clock.step(now, rng.choice((0, .1, .5)), rng.uniform(0, 24))
                self.assertTrue(0 <= order.at < 1)
                now = order.at

    def test_the_players_time_beats_the_story(self) -> None:
        for mode in ("freeze", "real", "loop"):
            clock = daytime.Clock(mode=mode, frozen_at=.5, loop_from=11, loop_to=13, story=daytime.StoryTime(goal=.9))
            now = daytime.fraction_of(12)
            self.assertLess(abs(daytime.distance(now, clock.step(now, .1, 12).at)), .3)


class Catalogue(unittest.TestCase):
    def test_every_layer_exists(self) -> None:
        new = {recipe.name for recipe in recipes.ALL}
        for look in catalog.LOOKS.values():
            for layer in (look.layer, *look.twins.values()):
                self.assertTrue(layer in new if layer.startswith("WTU_") else any(layer in sky for sky in catalog.SKIES.values()), layer)
            self.assertTrue(not look.classic or look.classic in new)
            self.assertTrue(set(look.instead.values()) <= set(catalog.LOOKS))
        self.assertEqual({r.name for r in recipes.NEW}, {look.layer for look in catalog.LOOKS.values() if look.needs_file})

    def test_whatever_is_asked_is_known_there(self) -> None:
        new = {recipe.name for recipe in recipes.ALL}
        for sky, layers in catalog.SKIES.items():
            for climate in ("grass", "snow", "desert", "crater") if sky == catalog.WORLD else (catalog.climate_of(sky, ""),):
                for name in (*catalog.LOOKS, *catalog.MOODS):
                    for logic in (True, False):
                        for file in (True, False):
                            shown = catalog.resolve(name, sky, climate, logic, file)
                            if shown is not None:
                                self.assertIn(shown.layer, layers | (new if file and sky in catalog.PACKED else set()), (sky, climate, name, logic, file))
                                self.assertTrue(not shown.plain or shown.plain in layers)
                            if file and sky in catalog.PACKED and not logic and not (name in catalog.LOOKS and catalog.LOOKS[name].base):
                                self.assertIsNotNone(shown, "without world logic any weather is possible anywhere")

    def test_world_logic(self) -> None:
        for name in catalog.LOOKS:
            if catalog.LOOKS[name].base:
                continue
            for climate, foreign in (("grass", "Snow|Dust|Whiteout|Ember"), ("snow", "Rain_(L|M|H)|Dust|Ember|Monsoon"), ("desert", "Snow|Rain_(L|M|H)|Whiteout|Monsoon")):
                shown = catalog.resolve(name, catalog.WORLD, climate, True, True)
                self.assertIsNone(re.search(foreign, shown.layer), (name, climate, shown))

    def test_traces(self) -> None:
        # what a vanilla weather sets back itself: the colour of the rain
        own = {r.name for r in recipes.NEW if any(k in recipes.NEUTRAL and k != "rain_colour" and r.values[k] != recipes.NEUTRAL[k] for k in r.values)}
        self.assertEqual(own, set(catalog.LEAVES_TRACES))

    def test_names(self) -> None:
        self.assertEqual(set(texts.NAMES), set(catalog.LOOKS))
        for pair in (*texts.NAMES.values(), *texts.T.values()):
            self.assertTrue(len(pair) == 2 and all(pair) and pair[0].count("{") == pair[1].count("{"))


class Stories(unittest.TestCase):
    def test_the_book(self) -> None:
        self.assertGreaterEqual(len(story_book.BOOK), 40)
        for look, family in story_book.RELATIVES.items():
            self.assertTrue({look, *family} <= set(catalog.LOOKS) | set(catalog.MOODS) and look not in family, look)
        for palette in story_book.PALETTES.values():
            self.assertTrue({name for name, *_rest in stories.parse(palette)} <= set(catalog.LOOKS) | set(catalog.MOODS))
        for story in story_book.BOOK.values():
            self.assertTrue(all(story.title) and all(story.whisper) and story.theme in stories.THEMES)
            reached, waiting = {story.first}, [story.first]
            while waiting:
                beat = story.beats[waiting.pop()]
                for look, *_rest in stories.parse(beat.looks):
                    self.assertTrue(look in catalog.LOOKS or look in catalog.MOODS, look)
                stories.time_of(beat.time)
                for name, *_rest in stories.parse(beat.next):
                    if name != stories.END and name not in reached:
                        reached.add(name)
                        waiting.append(name)
            self.assertEqual(reached, set(story.beats), story.name)

    def test_no_story_feels_scripted(self) -> None:
        """The order of the skies alone, without the lengths: at least 25 different ones in 60 runs, for every story."""
        rng = random.Random(7)
        for story in story_book.BOOK.values():
            runs, longest = set(), 0.0
            for _ in range(60):
                teller = stories.Teller(story_book.BOOK, rng, story_book.RELATIVES, story_book.PALETTES)
                teller.begin(story, 0.0)
                now, way = 0.0, []
                while teller.telling:
                    if not way or way[-1] != teller.look:
                        way.append(teller.look)
                    now += 5
                    teller.step(now)
                runs.add(tuple(way))
                longest = max(longest, now)
            self.assertGreaterEqual(len(runs), 25, story.name)
            self.assertLess(longest, 60 * 60, story.name)

    def test_choice_of_stories(self) -> None:
        teller, seen = stories.Teller(story_book.BOOK, random.Random(5)), []
        for _ in range(300):
            story = teller.pick({"nature", "cosmic"}, 22.0, "grass")
            self.assertTrue(stories.in_hours(22.0, story.hours) and story.theme in ("nature", "cosmic") and (not story.climates or "grass" in story.climates))
            teller.begin(story, 0)
            seen.append(story.name)
        self.assertTrue(all(a != b for a, b in zip(seen, seen[1:])))
        self.assertGreater(len(set(seen)), 12)

    def test_saved_and_loaded(self) -> None:
        teller = stories.Teller(story_book.BOOK, random.Random(1))
        teller.begin(story_book.BOOK["summer_storm"], 100.0)
        other = stories.Teller(story_book.BOOK, random.Random(2))
        other.load(teller.save(130.0), 5.0)
        self.assertEqual((other.story, other.beat, other.look), (teller.story, teller.beat, teller.look))
        self.assertAlmostEqual(other.left(5.0), teller.left(130.0), delta=0.2)


class Papers(unittest.TestCase):
    def test_every_place_names_the_same_version(self) -> None:
        """A link to an older file would install an older mod."""
        about = tomllib.loads((ROOT / "src" / "weather_time_ultra" / "pyproject.toml").read_text(encoding="utf-8"))
        number = about["project"]["version"]
        self.assertRegex(number, r"^[0-9]+(\.[0-9]+)+$")          # the SDK refuses anything else, the mod would not load
        version = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ")[1].split()[0]
        self.assertIn(version, (number, f"{number}-alpha"))
        base = f"https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v{version}/"
        self.assertEqual(about["tool"]["sdkmod"]["download"], base + "weather_time_ultra.sdkmod")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"https://\S+/releases/download/[^)\s]+", readme)
        self.assertEqual(len(links), 6)           # three files, two languages
        self.assertEqual([link for link in links if not link.startswith(base)], [])
        self.assertEqual(len(re.findall(rf"alpha \({re.escape(version)}\)", readme, re.I)), 2 if version.endswith("-alpha") else 0)


class Lottery(unittest.TestCase):
    def test_chances(self) -> None:
        self.assertTrue(set(lottery.DEFAULT) <= set(catalog.LOOKS))
        draw, count = lottery.Lottery(random.Random(1)), {"a": 0, "b": 0, "c": 0}
        for i in range(3000):
            count[draw.draw({"a": 6, "b": 3, "c": 1, "d": 0}, (5, 1), i)] += 1
        self.assertTrue(count["a"] > count["b"] > count["c"] > 0)
        self.assertEqual(draw.draw({}, (1, 1), 0), "")
        self.assertAlmostEqual(lottery.chance({"a": 1, "b": 3}, "a"), .25)


if __name__ == "__main__":
    unittest.main()
