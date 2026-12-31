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
catalog, daytime, letters, lottery, presets, stories, story_book, tints, words = (importlib.import_module("weather_time_ultra." + name) for name in (
    "catalog", "daytime", "letters", "lottery", "presets", "stories", "story_book", "tints", "words"))
import build_pack  # noqa: E402
import recipes  # noqa: E402

# Every sky under which a level of the game lies (build 26007962: all 23,502 levels were read), and what the mod takes it for.
LEVELS = (
    ("World_P", "tod_world_p", "Grasslands_Default_Cycle", "grass"), ("World_P", "tod_world_p", "Mountains_Default_Cycle", "snow"),
    ("World_P", "tod_world_p", "Mountains_Fortress_Default_Cycle", "snow"), ("World_P", "tod_world_p", "Shattered_Lands_Default_Cycle", "desert"),
    ("World_P", "tod_world_p", "Shattered_Lands_Crater_Default_Cycle", "crater"), ("Intro_P", "tod_world_p", "Prison_Intro", "grass"),
    ("World_P", "tod_city", "City_Default_New EV", "bare"), ("Cowbell_P", "tod_cowbell_p", "VotD_Default_Cycle", "snow"),
    ("VaultoftheDamned_P", "tod_cowbell_p", "VotD_Vault", "hall"), ("Harmonica_P", "tod_harmonica", "Harmonica_Solstice", "tropic"),
    ("Harmonica_P", "tod_harmonica", "Harmonica_Night", "tropic"), ("VolcanoFortress_P", "tod_harmonica", "Harmonica_Boss_Phase1", "tropic"),
    ("Banjo_P", "tod_banjo", "Banjo_Default_Cycle_Snow", "snow"), ("Banjo_P", "tod_banjo", "Banjo_Default_Cycle_NoSnow", "hall"),
    ("Cello_P", "tod_cello_p", "Cello_Default_Cycle", "bare"), ("Mandolin1_P", "tod_mandolin_p", "Mandolin_Default_Cycle", "bare"),
    ("Mandolin_CoS_P", "tod_mandolin_p", "CoS_Default_Cycle", "hall"), ("Harp_P", "tod_harp_p", "Harp_Default_Cycle", "desert"),
    ("Tuba_P", "tod_tuba", "Tuba_Default_Cycle", "bare"), ("Raid1_P", "tod_raid1_p", "Raid1_Default_Cycle", "bare"),
    ("Raid2_P", "tod_raid2", "Raid2_Default_Cycle_Base", "bare"), ("Viola_P", "tod_viola_p", "Viola_Cove_Sunrise", "grass"),
    ("Viola_ElpisVile_P", "tod_viola_p", "Viola_Elpis_Dungeon", "hall"),
    # skies the mod leaves alone: vaults, fortresses, the tower of the Timekeeper, Elpis
    ("UpperCity_P", "tod_uppercity", "UpperCity_Sunset", ""), ("Vault_Grasslands_P", "vault_cycles_2", "Grasslands_Vault_Default_Cycle", ""),
    ("Fortress_Grasslands_P", "bosses_cycle", "Fortress_Grasslands_Night", ""), ("Fortress_Mountains_P", "mountain_fortress_interior", "Mountain_Fortress_Interior_Base", ""),
    ("Elpis_P", "tod_elpis_asteroid", "ToD_Elpis_Boss", ""), ("ElpisElevator_P", "tod_elpis_elevator", "ToD_Elpis_Elevator", ""),
)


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
            for climate in ("grass", "snow", "desert", "crater", "hall") if sky == catalog.WORLD else (catalog.climate_of(sky, ""), "hall"):
                for name in (*catalog.LOOKS, *catalog.MOODS):
                    for logic in (True, False):
                        for file in (True, False):
                            shown = catalog.resolve(name, sky, climate, logic, file)
                            if shown is not None:
                                self.assertIn(shown.layer, layers | (new if file and sky in catalog.PACKED else set()), (sky, climate, name, logic, file))
                                self.assertTrue(not shown.plain or shown.plain in layers)
                            if file and sky in catalog.PACKED and not logic and not (name in catalog.LOOKS and catalog.LOOKS[name].base):
                                self.assertIsNotNone(shown, "without world logic any weather is possible anywhere")

    def test_the_levels_of_the_game(self) -> None:
        for level, sky, base, climate in LEVELS:
            with self.subTest(level=level, base=base):
                self.assertEqual(sky in catalog.SKIES, bool(climate))
                if climate:
                    self.assertEqual(catalog.climate_of(sky, base), climate)
                rain, aurora = (catalog.resolve(name, sky, climate, True, True) for name in ("rain", "aurora"))
                if climate in ("", "hall"):
                    self.assertEqual((rain, aurora), (None, None), "it does not rain in a room")
                else:
                    self.assertEqual(aurora.layer, "WTU_Aurora")
        used = {sky for _level, sky, _base, climate in LEVELS if climate}
        self.assertEqual(used, catalog.PACKED, "each of them gets the new weathers, and no other one")
        self.assertEqual(catalog.PACKED, {cycle.casefold() for cycle in build_pack.CYCLES}, "the weather file and the mod know the same skies")
        self.assertLessEqual({base for sky, base in catalog.DEFAULT_BASE.items() if sky in used}, {base for _level, _sky, base, _climate in LEVELS})

    def test_world_logic(self) -> None:
        for name in catalog.LOOKS:
            if catalog.LOOKS[name].base:
                continue
            for climate, foreign in (("grass", "Snow|Dust|Whiteout|Ember"), ("snow", "Rain_(L|M|H)|Dust|Ember|Monsoon"), ("desert", "Snow|Rain_(L|M|H)|Whiteout|Monsoon")):
                shown = catalog.resolve(name, catalog.WORLD, climate, True, True)
                self.assertIsNone(re.search(foreign, shown.layer.replace("DiamondDust", "DiamondIce")), (name, climate, shown))       # ice in the air

    def test_traces(self) -> None:
        # what a vanilla weather sets back itself: the colour of the rain
        own = {r.name for r in recipes.NEW if any(k in recipes.NEUTRAL and k != "rain_colour" and r.values[k] != recipes.NEUTRAL[k] for k in r.values)}
        self.assertEqual(own, set(catalog.LEAVES_TRACES))

    def test_three_times_as_much(self) -> None:
        """What the player can choose from, and that each name stands there once."""
        self.assertEqual(len(catalog.LOOKS), 210)
        self.assertEqual({group: sum(look.group == group for look in catalog.LOOKS.values()) for group in catalog.GROUPS},
                         {"vanilla": 16, "dlc": 4, "combo": 60, "storm": 22, "sky": 24, "colour": 23, "film": 25, "quiet": 36})
        self.assertEqual(set(tints.TINTS), set(catalog.LOOKS), "colours for the preview: site/scripts/tints.mjs")
        self.assertTrue(all(len(tints.bands(name)) == 6 for name in catalog.LOOKS))
        self.assertEqual(len(story_book.BOOK), 123)
        self.assertEqual(len(daytime.MOMENTS) + len(presets.LOOPS), 27)


class Words(unittest.TestCase):
    """Every language says everything, and with the same blanks to fill in."""

    def test_every_language_is_complete(self) -> None:
        english = words.words_of("en")
        for language in words.LANGUAGES:
            with self.subTest(language=language):
                texts = words.words_of(language)
                self.assertEqual(list(texts), list(english))
                for key, text in texts.items():
                    self.assertTrue(text.strip() == text and text, (language, key))
                    self.assertEqual(sorted(re.findall(r"{.*?}", text)), sorted(re.findall(r"{.*?}", english[key])), (language, key))
                if language != "en":              # names of weathers may be the same in two languages, explanations are not
                    same = [key for key, text in texts.items() if text == english[key] and (key.endswith((".about", ".say")) or len(text) > 40)]
                    self.assertEqual(same, [], language)

    def test_everything_has_words(self) -> None:
        texts = words.words_of("en")
        needed = {f"look.{name}{end}" for name in catalog.LOOKS for end in ("", ".about")} | {f"mood.{mood}" for mood in catalog.MOODS}
        needed |= {f"story.{name}{end}" for name in story_book.BOOK for end in ("", ".say")} | {f"moment.{name}" for name in daytime.MOMENTS}
        needed |= {f"loop.{name}" for name in presets.LOOPS} | {f"mix.{name}{end}" for name in presets.MIXES for end in ("", ".about")}
        self.assertLessEqual(needed, set(texts))
        extra = {key for key in texts if key.startswith(("look.", "story.", "moment.", "loop.", "mix.", "mood."))} - needed
        self.assertEqual(extra, set())

    def test_the_names_can_be_told_apart(self) -> None:
        """Two tiles with the same words would be a riddle."""
        for language in words.LANGUAGES:
            texts = words.words_of(language)
            for names in ([f"look.{name}" for name in catalog.LOOKS], [f"story.{name}" for name in story_book.BOOK], [f"moment.{m}" for m in daytime.MOMENTS]):
                seen: dict[str, str] = {}
                for key in names:
                    self.assertNotIn(texts[key], seen, (language, key, seen.get(texts[key])))
                    seen[texts[key]] = key

    def test_the_language_of_the_game(self) -> None:
        for culture, language in (("en", "en"), ("en-US", "en"), ("de", "de"), ("de-DE", "de"), ("es", "es"), ("es-ES", "es"), ("es-419", "es-419"),
                                  ("es-MX", "es-419"), ("pt-BR", "pt-BR"), ("pt", "pt-BR"), ("zh", "zh-Hans"), ("zh-Hans", "zh-Hans"), ("zh-CN", "zh-Hans"),
                                  ("zh-Hant", "zh-Hant"), ("zh-TW", "zh-Hant"), ("zh-Hant-HK", "zh-Hant"), ("ja", "ja"), ("ko-KR", "ko"), ("th", "th"),
                                  ("ru", "ru"), ("pl", "pl"), ("it", "it"), ("fr", "fr"), ("", "en"), ("xx", "en")):
            self.assertEqual(words.tongue(culture), language, culture)

    def test_lines(self) -> None:
        self.addCleanup(letters.use, "en")
        for language in words.LANGUAGES:
            letters.use(language)
            for key, text in words.words_of(language).items():
                if not key.endswith((".about", ".say")):
                    continue
                for room, size in ((300, 16), (640, 15), (980, 14)):
                    lines = letters.wrap(text, room, size).split("\n")
                    self.assertEqual("".join("".join(lines).split()), "".join(text.split()), (language, key))
                    for line in lines:
                        self.assertLessEqual(letters.width(line) * size, room, (language, key, line))
        self.assertEqual(letters.fit("Rain", 200, 17), 17)
        self.assertLess(letters.fit("A very long name for a weather", 120, 17), 17)


class Presets(unittest.TestCase):
    def test_mixes(self) -> None:
        for name, mix in presets.MIXES.items():
            self.assertTrue(set(mix) <= set(catalog.LOOKS) and all(1 <= count <= lottery.MOST for count in mix.values()), name)
            self.assertEqual(presets.mix_of(dict(mix)), name)
            self.assertTrue(len(mix) >= 12 or name == "nothing", name)
        self.assertEqual(presets.mix_of({"clear": 7}), "")

    def test_loops(self) -> None:
        for name, (start, end, speed) in presets.LOOPS.items():
            self.assertTrue(0 <= start <= 24 and 0 <= end <= 24 and 0.1 <= speed <= 60, name)
            self.assertTrue(daytime.in_loop(start, start, end) and daytime.in_loop(end, start, end))
        self.assertTrue(daytime.in_loop(23, 21, 4) and daytime.in_loop(2, 21, 4) and not daytime.in_loop(12, 21, 4))


class Stories(unittest.TestCase):
    def test_the_book(self) -> None:
        for look, family in story_book.RELATIVES.items():
            self.assertTrue({look, *family} <= set(catalog.LOOKS) | set(catalog.MOODS) and look not in family, look)
        for palette in story_book.PALETTES.values():
            self.assertTrue({name for name, *_rest in stories.parse(palette)} <= set(catalog.LOOKS) | set(catalog.MOODS))
        for story in story_book.BOOK.values():
            self.assertIn(story.theme, stories.THEMES)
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

    @staticmethod
    def teller(rng: random.Random, stay: float = 3.0) -> stories.Teller:
        return stories.Teller(story_book.BOOK, rng, story_book.RELATIVES, story_book.PALETTES, story_book.STRONG, story_book.MILD, story_book.RARE, stay)

    def weathers(self, stay: float = 3.0, rounds: int = 12) -> list[list[tuple[str, float, float]]]:
        """Every story some times: (look, seconds it needs to arrive, seconds it is fully there)."""
        told = []
        for story in story_book.BOOK.values():
            for seed in range(rounds):
                teller, now, way = self.teller(random.Random(seed), stay), 0.0, []
                teller.begin(story, 0.0)
                begun, look, fade = 0.0, teller.look, teller.fade
                while teller.telling:
                    now += 1
                    teller.step(now)
                    if teller.look != look:
                        way.append((look, fade, now - begun - fade))
                        begun, look, fade = now, teller.look, teller.fade
                told.append(way)
        return told

    def test_every_weather_has_its_time(self) -> None:
        """What the owner asked for after the test in the game: about three minutes, counted from the moment it is fully there."""
        for stay in (1.0, 3.0, 7.0):
            told = self.weathers(stay)
            there = sorted(full for way in told for _look, _fade, full in way)
            self.assertGreaterEqual(there[0], 0.55 * 60 * stay, "the shortest: rain that gets stronger in between")
            self.assertGreaterEqual(there[len(there) // 20], 0.75 * 60 * stay)
            self.assertAlmostEqual(there[len(there) // 2] / 60 / stay, 1.1, delta=0.15)
        long = sorted(sum(fade + full for _look, fade, full in way) / 60 for way in self.weathers(3.0))
        tenth = len(long) // 10
        self.assertTrue(11 <= long[tenth] and 15 <= long[5 * tenth] <= 21 and long[9 * tenth] <= 29, (long[tenth], long[5 * tenth], long[9 * tenth]))

    def test_time_to_breathe_after_a_storm(self) -> None:
        after = [(one[0], two[0]) for way in self.weathers() for one, two in zip(way, way[1:]) if one[0] in story_book.STRONG]
        self.assertGreater(len(after), 200)
        breaths = [pair for pair in after if pair == ("fall3", "fall2")]    # within a beat the same rain only gets weaker
        self.assertEqual([pair for pair in after if pair[1] not in story_book.MILD and pair not in breaths], [])
        self.assertFalse([way for way in self.weathers() if way and way[-1][0] in story_book.STRONG], "no story ends in the middle of a storm")

    def test_rare_skies_stay_longer(self) -> None:
        told = [one for way in self.weathers() for one in way]
        mean = lambda some: sum(some) / len(some)  # noqa: E731
        rare, usual = mean([full for look, _f, full in told if look in story_book.RARE]), mean([full for look, _f, full in told if look not in story_book.RARE])
        self.assertTrue(1.25 < rare / usual < 1.7, rare / usual)

    def test_only_the_strength_changes_within_a_beat(self) -> None:
        changes = []
        for story in story_book.BOOK.values():
            for seed in range(6):
                teller, now = self.teller(random.Random(seed)), 0.0
                teller.begin(story, 0.0)
                breathe = teller._breathe
                teller._breathe = lambda teller=teller, breathe=breathe: (changes.append(teller.look), breathe(), changes.append(teller.look))[1]
                while teller.telling:
                    now += 2
                    teller.step(now)
        self.assertGreater(len(changes), 60)
        self.assertLessEqual(set(changes), {"fall1", "fall2", "fall3"})

    def test_the_scale_counts_at_once(self) -> None:
        teller = self.teller(random.Random(3), 3.0)
        teller.begin(story_book.BOOK["summer_storm"], 0.0)
        for now in (2.0, 200.0):                  # while it is still arriving, and when it is there
            left, way = teller.left(now), max(teller._there - now, 0.0)
            teller.set_stay(6.0, now)
            self.assertAlmostEqual(teller.left(now), way + 2 * (left - way), delta=0.1)
            teller.set_stay(1.0, now)
            self.assertAlmostEqual(teller.left(now), way + (left - way) / 3, delta=0.1, msg="it still arrives")
            teller.set_stay(3.0, now)

    def test_no_story_feels_scripted(self) -> None:
        """The order of the skies alone, without the lengths: at least 25 different ones in 60 runs, for every story."""
        rng = random.Random(7)
        for story in story_book.BOOK.values():
            runs, longest = set(), 0.0
            for _ in range(60):
                teller = self.teller(rng)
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
            self.assertLess(longest, 65 * 60, story.name)

    def test_a_loaded_story_shows_its_weather_first(self) -> None:
        for seed in range(40):
            teller = self.teller(random.Random(seed))
            teller.begin(story_book.BOOK["summer_storm"], 0.0)
            now = teller._until - 6.0
            teller.step(now)
            if not teller.telling:
                continue
            other = self.teller(random.Random(seed + 1))
            other.load(teller.save(now), 0.0)
            self.assertGreaterEqual(other.left(0.0), other.fade + 60, seed)
            self.assertEqual(other._after, teller._after)

    def test_choice_of_stories(self) -> None:
        teller, seen = stories.Teller(story_book.BOOK, random.Random(5)), []
        for _ in range(300):
            story = teller.pick({name for name, story in story_book.BOOK.items() if story.theme in ("nature", "cosmic")}, 22.0, "grass")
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
