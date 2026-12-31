"""Friends without the weather file see what comes closest, and nobody who has it sees anything of that.   python -I tests/test_friends.py"""

import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parents[1] / "src" / "weather_time_ultra"))
import session as se  # noqa: E402
import standins  # noqa: E402

# a weather for which another base sky brings friends in the grassland closer, and what the table says about it
LOOK = "crimson_aurora"
PLAIN, _, UNDER = importlib.import_module("likeness").LIKENESS[LOOK].split()[0].partition("@")
assert UNDER, "take another weather for these tests"


class FriendsTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, stories: bool = False, **named: Any) -> se.Session:
        """The host has the file, his first friend not, the second one has it."""
        game = se.Session(self.tmp, **{"time": 0.4, "guests": 2, **named})
        for friend in game.guests[1:]:
            friend.layers |= {name.casefold() for name in se.new_layers()}
        game.settings.stories_on.value = stories
        game.run(2)
        return game

    def test_the_table(self) -> None:
        game = self.game()
        likeness, catalog = game.part("likeness").LIKENESS, game.part("catalog")
        self.assertEqual(set(likeness), {look.name for look in catalog.LOOKS.values() if look.needs_file})
        for name, row in likeness.items():
            parts = [part.partition("@") for part in row.split()]
            self.assertEqual(len(parts), len(catalog.OPEN_CLIMATES), name)
            for climate, (layer, _, under) in zip(catalog.OPEN_CLIMATES, parts):
                self.assertIn(layer, catalog.SKIES[catalog.WORLD], name)
                self.assertTrue(not under or under.casefold() in catalog._BASES and not catalog.LOOKS[name].home, (name, under))
                shown = catalog.resolve(name, catalog.WORLD, climate, False, True)
                self.assertEqual((shown.plain, shown.under), (layer, under))
                falls = any(word in layer for word in ("Rain", "RAIN", "Snow", "Dust", "Crater"))            # the crater has a storm of its own
                self.assertFalse(catalog.LOOKS[name].mood in ("fall3", "wild") and not falls, (name, climate, "a storm is never answered with a clear sky"))

    def test_who_has_the_file_sees_no_other_weather_in_between(self) -> None:
        """Up to 0.15.0 the host saw the closest weather of the game for half of each change, only because a friend was there."""
        game = self.game()
        looks = ("aurora", "giant_sun", "violet_aurora", "hurricane", "velvet_night", "noir", "milk_fog", "lagoon")
        for look in looks:
            game.do(lambda look=look: game.director.choose(look), 0.1)
            for _ in range(60):
                game.run(0.5, 0.1)
                for sky in (game.sky, game.guests[1]):
                    self.assertFalse([layer for layer, share in sky.mix.get(game.zones[0].base, {}).items() if layer and not layer.startswith("WTU_") and share > 0.01], look)
            friend = game.guests[0].weather[game.zones[0].base]
            self.assertEqual(friend, game.part("catalog").resolve(look, "tod_world_p", "grass", True, True).plain, look)
        for sky in (game.sky, *game.guests):
            self.assertLess(sky.worst_leap, 0.1)

    def test_a_whole_evening_of_stories(self) -> None:
        game = self.game(stories=True)
        game.settings.quiet.value = 3
        resolve, helped, before, since = game.part("catalog").resolve, [], "", 0
        for _ in range(600):
            game.run(3, 0.1)
            base, look = game.zones[0].base, game.director.ruling
            since = since + 1 if look == before else 0                       # up to seven seconds a neutral weather sets the colours back
            if since > 4 and (shown := resolve(look, "tod_world_p", "grass", True, True)) is not None and not game.part("catalog").LOOKS[look].base:
                helped.append((look, base, shown.under or game.zones[0].StartLayer, game.guests[0].weather.get(base, ""), shown.plain))
            before = look
            self.assertFalse([layer for layer, share in game.sky.mix.get(base, {}).items() if layer and not layer.startswith(("WTU_", "Global_")) and share > 0.01
                              and not game.part("catalog").LOOKS[game.director.ruling].base], game.director.ruling)
        self.assertGreater(len(helped), 300)
        self.assertEqual([row for row in helped if row[1] != row[2] or row[3] != row[4]], [], "his closest weather, and the sky below that helps it")
        self.assertLess(max(sky.worst_leap for sky in (game.sky, *game.guests)), 0.2)

    def test_the_sky_below_stays_while_the_host_walks(self) -> None:
        game = self.game(time=0.86)
        d = game.director
        game.do(lambda: d.choose(LOOK), 30)
        self.assertEqual({zone.base for zone in game.zones}, {UNDER})
        asked = len(game.sky.log)
        for x in (1000.0, 2000.0, 0.0):
            game.stand(x)
            game.run(20)
            self.assertEqual({zone.base for zone in game.zones}, {UNDER})
        self.assertEqual(len(game.sky.log), asked, "nothing is asked for again")
        game.stand(1000.0)
        game.run(2)
        self.assertEqual(d.climate, "snow", "the window speaks of the region he stands in, not of the sky above it")

    def test_only_for_friends(self) -> None:
        game = self.game(guests=0, time=0.86)
        d, s = game.director, game.settings
        own = {zone.base for zone in game.zones}
        game.do(lambda: d.choose(LOOK), 30)
        self.assertEqual({zone.base for zone in game.zones}, own, "alone nobody needs it")
        game.join()
        game.run(30)
        self.assertEqual({zone.base for zone in game.zones}, {UNDER})
        self.assertEqual(game.guests[0].weather[UNDER], PLAIN)
        s.similar.value = False
        game.run(30)
        self.assertEqual({zone.base for zone in game.zones}, own)
        self.assertEqual(game.sky.weather[se.GRASS], "WTU_CrimsonAurora")

    def test_the_host_without_the_file(self) -> None:
        game = self.game(file=False, guests=0, time=0.86)
        game.do(lambda: game.director.choose(LOOK), 30)
        self.assertEqual({(zone.base, game.sky.weather[zone.base]) for zone in game.zones}, {(UNDER, PLAIN)})
        game.do(game.director.let_go, 40)
        self.assertEqual({zone.base for zone in game.zones}, {zone.StartLayer for zone in game.zones})

    def test_not_over_weathers_of_single_regions(self) -> None:
        game = self.game(time=0.86)
        game.do(lambda: game.director.choose(LOOK, "snow"), 30)
        self.assertEqual({zone.base for zone in game.zones}, {zone.StartLayer for zone in game.zones}, "one sky for all of them would take the others away")

    # --- the veil
    def test_no_veil_unless_somebody_wants_it(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("ultraviolet"), 60)
        self.assertEqual([friend.pc.calls for friend in game.guests], [0, 0])

    def test_the_veil(self) -> None:
        game = self.game()
        d, s = game.director, game.settings
        s.veil.value = True
        for look, strongest in (("ultraviolet", 2), ("orange_world", 0)):
            game.do(lambda look=look: d.choose(look), 45)
            for friend in game.guests:
                self.assertTrue(friend.pc.enabled and 0.03 <= friend.pc.alpha <= 0.16, look)
                self.assertEqual(max(range(3), key=lambda i: friend.pc.colour[i]), strongest, look)  # noqa: B023 - used at once
        calls = game.guests[0].pc.calls
        game.run(300)
        self.assertLessEqual(game.guests[0].pc.calls - calls, 6, "once a minute, for the fades of the game that take it away")
        game.guests[0].pc.enabled = False         # the friend was down: the game had a fade of its own
        game.run(65)
        self.assertTrue(game.guests[0].pc.enabled)
        game.do(lambda: d.choose("rain"), 60)
        self.assertFalse(any(friend.pc.enabled for friend in game.guests), "everybody sees rain, so nobody needs it")
        game.do(lambda: d.choose("ultraviolet"), 45)
        s.veil.value = False
        game.run(45)
        self.assertFalse(any(friend.pc.enabled for friend in game.guests))

    def test_the_veil_ends_with_the_mod(self) -> None:
        for end in (lambda game: game.mod.disable(), lambda game: game.package.take_out()):
            game = self.game()
            game.settings.veil.value = True
            game.do(lambda game=game: game.director.choose("ultraviolet"), 45)
            self.assertTrue(game.guests[0].pc.enabled)
            end(game)
            self.assertFalse(any(friend.pc.enabled for friend in game.guests), "at once, not after some seconds")

    def test_nothing_of_it_stays_on_the_next_map(self) -> None:
        """Whether a friend keeps his camera on the way to another map is up to the game."""
        game = self.game()
        game.settings.veil.value = True
        game.do(lambda: game.director.choose("ultraviolet"), 45)
        game.do(lambda: game.director.choose("rain"), 0.2)
        game.pc.Pawn = None
        game.run(2)
        sky = se.Sky(se.vanilla_layers() | se.new_layers(), True, 0.4)
        sky.guests = [se.Sky(se.vanilla_layers(), False, 0.4) for _ in range(2)]
        for friend in sky.guests:
            friend.pc.enabled = True              # the camera of the map before
        game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS)]
        game.travel()
        game.run(16)
        self.assertFalse(any(friend.pc.enabled for friend in game.guests))
        late = game.join()                        # his journey took longer
        late.pc.enabled = True
        game.run(16)
        self.assertFalse(late.pc.enabled)
        game.run(200)
        calls = game.guests[0].pc.calls
        game.run(300)
        self.assertEqual(game.guests[0].pc.calls, calls, "then it is enough")

    def test_the_report_says_what_friends_see(self) -> None:
        game = self.game(time=0.86)
        game.do(lambda: game.director.choose(LOOK), 20)
        line = next(line for line in game.package.report() if line.startswith("friends without it"))
        self.assertIn(f"closest weather {PLAIN}, sky below it {UNDER} (on), veil none (off)", line)

    def test_a_friend_who_comes_later(self) -> None:
        game = self.game(guests=1)
        game.settings.veil.value = True
        game.do(lambda: game.director.choose("ultraviolet"), 45)
        friend = game.join()
        game.run(16)
        self.assertTrue(friend.pc.enabled)


if __name__ == "__main__":
    unittest.main()
