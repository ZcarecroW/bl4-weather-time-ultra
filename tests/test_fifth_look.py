"""What a second reader found in 0.16.0 before it was published, each with its proof.   python -I tests/test_fifth_look.py"""

import importlib
import random
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from typing import Any
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parents[1] / "src" / "weather_time_ultra"))
import session as se  # noqa: E402
import standins  # noqa: E402

# a weather for which another base sky brings friends in the grassland closer, and what the table says about it
LOOK = "crimson_aurora"
PLAIN, _, UNDER = importlib.import_module("likeness").LIKENESS[LOOK].split()[0].partition("@")
assert UNDER, "take another weather for these tests"

sys.path.insert(0, str(se.ROOT / "pack"))
import recipes  # noqa: E402


def falls(layer: str) -> str:
    return "snow" if "Snow" in layer else "dust" if "Dust" in layer or "Crater" in layer else "rain" if "rain" in layer.casefold() else ""


class FifthLookTest(unittest.TestCase):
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

    # --- 1: a region that is not loaded when the mod goes
    def own(self, game: se.Session) -> list[tuple[str, str]]:
        return [(zone.base, zone.StartLayer) for zone in game.zones if zone.base != zone.StartLayer]

    def test_a_region_that_comes_back_after_the_mod_has_gone(self) -> None:
        """It kept the sky of another region until the next map: for the game its base sky is a note under the name of the zone, and only the
        zone itself can change it."""
        for how in ("off", "removed", "off, then removed", "off without a body"):
            with self.subTest(how=how):
                game = self.game(guests=1, time=0.86)
                game.do(lambda game=game: game.director.choose(LOOK), 30)
                self.assertTrue(self.own(game))
                gone = [game.zones.pop(), game.zones.pop()]
                game.run(3)
                if how == "off without a body":
                    game.pc.Pawn, pawn = None, game.pc.Pawn
                    game.run(0.2)
                if how == "removed":
                    game.package.take_out()
                else:
                    game.mod.disable()
                    if how == "off, then removed":
                        game.run(2)
                        game.package.take_out()
                if how == "off without a body":
                    game.pc.Pawn = pawn
                game.run(40)
                self.assertEqual(self.own(game), [])
                game.zones.append(gone.pop())
                game.run(3)
                self.assertEqual(self.own(game), [], "the first one")
                self.assertTrue(game.package.aftercare.get_active_count(), "one is still missing")
                asked = len(game.sky.log)
                game.run(60)
                self.assertEqual(len(game.sky.log), asked, "it asks for no weather")
                game.zones.append(gone.pop())
                game.run(3)
                self.assertEqual(self.own(game), [], "and the second")
                self.assertFalse(game.package.aftercare.get_active_count(), "then nothing of the mod runs any more")

    def test_one_error_does_not_end_the_care_and_many_do(self) -> None:
        for errors, right in ((1, True), (1000, False)):
            with self.subTest(errors=errors):
                game = self.game(guests=1, time=0.86)
                game.do(lambda game=game: game.director.choose(LOOK), 30)
                gone = game.zones.pop()
                game.run(3)
                game.mod.disable()
                left, change = [errors], se.Zone.TransitionBaseLayer

                def refuses(zone: Any, base: str, seconds: float, left: list[int] = left, change: Any = change) -> None:
                    left[0] -= 1
                    if left[0] >= 0:
                        raise RuntimeError("not now")
                    change(zone, base, seconds)

                game.zones.append(gone)
                with mock.patch.object(se.Zone, "TransitionBaseLayer", refuses):
                    game.run(30)
                self.assertEqual(self.own(game) == [], right)
                self.assertFalse(game.package.aftercare.get_active_count(), "in both cases it ends")
                self.assertEqual(len(standins.ERRORS), 1, "said once")
                standins.ERRORS.clear()

    def test_nothing_runs_on_when_all_regions_were_there(self) -> None:
        game = self.game(guests=1, time=0.86)
        game.do(lambda: game.director.choose(LOOK), 30)
        game.mod.disable()
        self.assertFalse(game.package.aftercare.get_active_count())
        self.assertEqual(self.own(game), [])

    def test_the_care_ends_with_the_map_and_with_the_mod(self) -> None:
        game = self.game(guests=1, time=0.86)
        game.do(lambda: game.director.choose(LOOK), 30)
        gone = game.zones.pop()
        game.run(3)
        game.mod.disable()
        self.assertTrue(game.package.aftercare.get_active_count())
        game.mod.enable()                         # from here on the mod looks after it itself
        self.assertFalse(game.package.aftercare.get_active_count())
        game.run(5)
        game.mod.disable()
        self.assertTrue(game.package.aftercare.get_active_count())
        for zone in (*game.zones, gone):
            standins.free(zone)
        sky = se.Sky(se.vanilla_layers(), True, 0.4)
        game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS)]
        game.travel()
        game.run(5)
        self.assertFalse(game.package.aftercare.get_active_count(), "another map knows nothing of it")

    def test_evenings_with_a_friend_leave_no_foreign_sky(self) -> None:
        for seed in range(6):
            game = self.game(stories=True, guests=1, time=(0.8 + seed * 0.07) % 1.0)
            game.director.rng.seed(seed)
            game.settings.quiet.value = 5
            game.run(200 + 40 * seed, 0.5)
            gone = game.zones.pop()
            game.run(2)
            game.mod.disable()
            game.run(10)
            game.zones.append(gone)
            game.run(5)
            self.assertEqual(self.own(game), [], seed)

    # --- 2: without the weather file
    def test_what_falls_stays_what_it_is_without_the_file(self) -> None:
        """A summer storm brought dust, the first snow rain: any combination of the same strength took the place of the weather."""
        wonders, catalog = (self.game().part(name) for name in ("wonders", "catalog"))
        rng, seen = random.Random(1), Counter()
        for climate, names in (("grass", ("light_rain", "rain", "heavy_rain", "fall1", "fall3")), ("snow", ("light_snow", "snow", "heavy_snow", "fall2")),
                               ("desert", ("light_dust", "dust", "heavy_dust", "fall3")), ("crater", ("dust", "fall3"))):
            place = wonders.Place("tod_world_p", climate, True, False)
            for name in names:
                wanted = falls(catalog.resolve(name, *place).layer)
                for theme in ("nature", "dread", "cosmic", "madness"):
                    for hour in range(24):
                        when = wonders.DAY if 6 <= hour < 20 else wonders.NIGHT
                        shown = wonders.special(name, theme, place, when, float(hour), rng)
                        self.assertEqual(falls(catalog.resolve(shown, *place).layer), wanted, (climate, name, theme, hour, shown))
                        self.assertFalse(wonders.ordinary(shown, place, when), (climate, name, theme, hour, shown))
                        seen[shown] += 1
        self.assertGreater(len(seen), 12)

    def test_no_chapter_without_a_special_sky_in_the_open_world(self) -> None:
        """Every look of the book, every region, every hour: also where the world logic makes a neon rain a clear evening."""
        wonders, book, stories = (self.game().part(name) for name in ("wonders", "story_book", "stories"))
        names = {name for story in book.BOOK.values() for beat in story.beats.values() for name, *_rest in stories.parse(beat.looks)}
        rng, dull = random.Random(4), Counter()
        for climate in ("grass", "snow", "desert", "crater"):
            place = wonders.Place("tod_world_p", climate, True, False)
            for name in sorted(names):
                for hour in range(0, 24, 3):
                    when = wonders.DAY if 6 <= hour < 20 else wonders.NIGHT
                    shown = wonders.special(name, "cosmic", place, when, float(hour), rng)
                    dull[climate, name] += wonders.ordinary(shown, place, when)
        self.assertEqual({key: many for key, many in dull.items() if many}, {})

    def test_a_summer_storm_is_wet_and_the_first_snow_white(self) -> None:
        for story, x, right in (("summer_storm", 0.0, "rain"), ("first_snow", 1000.0, "snow")):
            for file in (False, True):
                found: Counter[str] = Counter()
                for seed in range(3):
                    game = self.game(time=0.45, file=file)
                    game.stand(x)
                    game.run(1.2)
                    d = game.director
                    d.rng.seed(seed)
                    game.do(lambda d=d, story=story: d.tell(story), 2)
                    for _ in range(110):
                        game.run(5, 0.5)
                        if not d.teller.telling:
                            break
                        layer = game.sky.weather[d.place[1]]
                        carrier = next((recipe.carrier for recipe in recipes.NEW if recipe.name == layer), "")
                        found[carrier if carrier in ("rain", "snow", "dust") else falls(layer)] += 1
                self.assertGreater(found[right], 0.25 * sum(found.values()), (story, file, found))
                self.assertLess(sum(found[other] for other in ("rain", "snow", "dust") if other != right), 0.08 * sum(found.values()), (story, file, found))

    # --- 3: no time for the lottery
    def test_quiet_stretches_always_last_a_moment(self) -> None:
        """0 minutes were the same as no quiet stretches, only that nobody said what it means for the lottery."""
        game = self.game(stories=True)
        s = game.settings
        s.quiet.value = 0
        self.assertGreaterEqual(s.number(s.quiet), 1.0)
        s.lottery_on.value = True
        drawn = 0
        for _ in range(120):
            game.run(30, 0.5)
            drawn += bool(game.director.lottery.current and not game.director.teller.telling)
        self.assertGreater(drawn, 0)
        window = game.package.window
        game.press("F2")
        game.run(0.3)
        game.click("tab.stories")
        game.run(0.6)
        self.assertNotIn("0 min", [item.text for item in se.drawn(game)])
        self.assertTrue(window.is_open)

    # --- 4: what lies over the sky of Elpis states everything that this sky does not
    def test_over_elpis_no_glow_stays_from_the_weather_before(self) -> None:
        game = self.game()
        likeness, catalog = game.part("likeness").LIKENESS, game.part("catalog")
        by_layer = {recipe.name: recipe for recipe in recipes.NEW}
        over = [name for name, row in likeness.items() if "Return_From_Elpis" in row]
        self.assertGreater(len(over), 5)
        for name in over:
            self.assertLessEqual(set(recipes.UNSAID), set(recipes.values_of(by_layer[catalog.LOOKS[name].layer])), name)

    # --- 5: a friend who came just before the mod was switched on
    def test_the_light_of_a_friend_who_came_in_the_moment_of_switching_on(self) -> None:
        game = self.game(time=0.4)
        game.do(lambda: game.director.freeze(True), 5)
        game.mod.disable()
        game.run(300, 0.5)
        friend = game.join()
        game.run(0.3)
        game.mod.enable()
        game.run(60)
        apart = abs((friend.light.seen[0] - friend.shown[0] + 0.5) % 1.0 - 0.5) * 1440
        self.assertLess(apart, 20, "minutes of the day")

    # --- 6: small things
    def test_the_switch_counts_for_a_host_without_the_file(self) -> None:
        game = self.game(file=False, time=0.86)
        game.settings.similar.value = False
        game.do(lambda: game.director.choose(LOOK), 20)
        self.assertEqual(self.own(game), [], "only the closest weather")
        self.assertEqual(game.sky.weather[se.GRASS], PLAIN)
        game.settings.similar.value = True
        game.run(20)
        self.assertEqual({zone.base for zone in game.zones}, {UNDER})

    def test_no_text_of_a_server_gets_into_the_log(self) -> None:
        from http.client import BadStatusLine
        game = self.game()
        game.mod.version, game.github = "0.16.0", BadStatusLine("HTTP/1.1 <b>visit evil.example</b>")
        game.press("F2")
        game.run(0.5)
        game.click("tab.settings")
        game.run(1)
        game.click("update")
        game.run(1)
        self.assertEqual(game.package.window.updates.state, "failed")
        said = " ".join((*standins.ERRORS, *game.package.report()))
        self.assertIn("BadStatusLine", said)
        self.assertNotIn("evil", said)
        standins.ERRORS.clear()


if __name__ == "__main__":
    unittest.main()
