"""What the game itself does with the sky: missions and boss fights that set the clock or swap the base sky, rooms, and the map whose
forecast names weathers it does not have. All of it was read in the scripts and levels of the game (docs/how-it-works.md, "Every sky of the
game").

    python -I tests/test_other_skies.py
"""

import random
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

HOUSE, OUTSIDE = "Banjo_Default_Cycle_NoSnow", "Banjo_Default_Cycle_Snow"


def apart(a: float, b: float) -> float:
    """Seconds of the game's day."""
    return abs((a - b + 0.5) % 1.0 - 0.5) * se.DAY


class OtherSkies(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, stories: bool = False, base: str = "", rooms: tuple[str, ...] = (), **named: Any) -> se.Session:
        """``base``: the map's own sky; ``rooms``: zones inside it, the first one around the place 1000."""
        game = se.Session(self.tmp, **{"time": 0.4, **named})
        if base:
            game.zones[0].StartLayer = base
        game.zones += [se.Zone("TimeOfDayVolume", game.sky, room, ((i + 1) * 1000.0, 400.0)) for i, room in enumerate(rooms)]
        game.settings.stories_on.value = stories
        game.run(2)
        return game

    # --- rooms
    def test_it_does_not_snow_in_a_house(self) -> None:
        game = self.game(sky="ToD_Banjo", base=OUTSIDE, rooms=(HOUSE,), guests=1)
        d = game.director
        game.do(lambda: d.choose("heavy_snow"), 3)
        self.assertIn(OUTSIDE, game.sky.weather)
        self.assertNotIn(HOUSE, game.sky.weather)
        self.assertEqual(game.guests[0].weather[OUTSIDE], game.sky.weather[OUTSIDE])
        game.settings.world_logic.value = False
        game.run(3)
        self.assertIn(HOUSE, game.sky.weather, "without the world logic any weather goes anywhere")
        game.settings.world_logic.value = True
        game.run(3)
        self.assertNotIn(HOUSE, game.sky.held, "and it leaves again")

    def test_a_vault(self) -> None:
        game = self.game(sky="ToD_Cowbell_P", base="VotD_Vault")
        d = game.director
        self.assertEqual(d.climate, "hall")
        game.do(lambda: d.choose("heavy_snow"), 3)
        self.assertEqual(game.sky.weather, {})
        self.assertIn(game.word("here.hall"), " ".join(i.text.replace("\n", " ") for i in se.drawn(game)))
        question = d.rules.weather("heavy_snow")
        self.assertEqual([c.text for c in question.changes], [game.word("change.logic_off", game.word("look.heavy_snow"), game.word("own_weather"))])
        question.answer()
        game.run(3)
        self.assertEqual(len(game.sky.weather), 1)

    def test_no_story_begins_in_a_room(self) -> None:
        game = self.game(stories=True, sky="ToD_Banjo", base=OUTSIDE, rooms=(HOUSE,))
        d = game.director
        game.stand(1000.0)
        game.run(2)
        d._story_at = 0.0
        game.run(130, 0.1)
        self.assertFalse(d.teller.telling)
        game.stand(9000.0)
        game.run(65, 0.1)
        self.assertTrue(d.teller.telling, "soon after he has gone out")
        game.stand(1000.0)
        game.run(5)
        self.assertTrue(d.teller.telling, "one that is being told goes on outside")

    # --- the map of bounty pack 5
    def test_the_map_that_has_a_forecast_and_no_weathers(self) -> None:
        catalog = self.game().part("catalog")
        for name, layer in (("rain", "WTU_Rain"), ("clear", "WTU_Clear"), ("foggy", "WTU_Fog"), ("fall3", "WTU_Downpour"), ("calm", "WTU_Clear"), ("aurora", "WTU_Aurora")):
            shown = catalog.resolve(name, "tod_viola_p", "grass", True, True)
            self.assertEqual((shown.layer, shown.plain), (layer, ""), name)
            self.assertIsNone(catalog.resolve(name, "tod_viola_p", "grass", True, False), "nothing without the weather file, and nothing that is not there")
        game = self.game(sky="ToD_Viola_P", base="Viola_Cove_Sunrise", guests=1)
        game.do(lambda: game.director.choose("rain"), 3)
        self.assertEqual(game.sky.weather, {"Viola_Cove_Sunrise": "WTU_Rain"})
        self.assertEqual(game.guests[0].weather.get("Viola_Cove_Sunrise", ""), "")
        game.do(lambda: game.director.tell("summer_storm"), 3)
        self.assertTrue(game.sky.weather["Viola_Cove_Sunrise"].startswith("WTU_"))
        game.do(game.director.free, 62)
        self.assertEqual(game.sky.held, set())

    def test_stories_begin_on_that_map_too(self) -> None:
        game = self.game(stories=True, sky="ToD_Viola_P", base="Viola_Cove")
        game.director._story_at = 0.0
        game.run(2)
        self.assertTrue(game.director.teller.telling)

    # --- a boss fight that swaps the base sky
    def test_the_weather_follows_into_another_base_sky(self) -> None:
        for look in ("monsoon_dlc", "aurora"):
            game = self.game(sky="ToD_Harmonica", base="Harmonica_Boss_Phase1", guests=1)
            d = game.director
            game.do(lambda look=look: d.choose(look), 3)
            layer = game.sky.weather["Harmonica_Boss_Phase1"]
            game.swap("Harmonica_Boss_Phase2")
            game.run(3)
            self.assertEqual(game.sky.weather.get("Harmonica_Boss_Phase2"), layer)
            game.run(60, 0.1)
            self.assertEqual(d.keeper.refused, set(), "it was looked for in the old forecast, never found there, and given up for good")
            self.assertEqual(game.sky.weather["Harmonica_Boss_Phase2"], layer)
            game.do(lambda: d.choose("volcano"), 16)          # an aurora colours the edges of the figures: a neutral sky first
            self.assertEqual(game.sky.weather["Harmonica_Boss_Phase2"], "Volcano")
            game.swap("Harmonica_Boss_Phase1")
            game.run(60)
            self.assertEqual(game.sky.weather["Harmonica_Boss_Phase1"], "Volcano")
            game.do(d.free, 20)
            self.assertNotIn("Harmonica_Boss_Phase1", game.sky.held)

    def test_switched_off_in_the_middle_of_the_fight(self) -> None:
        game = self.game(sky="ToD_Harmonica", base="Harmonica_Boss_Phase1")
        game.do(lambda: game.director.choose("monsoon_dlc"), 3)
        game.swap("Harmonica_Boss_Phase2")
        game.run(3)
        game.mod.disable()
        game.run(15)
        self.assertEqual(game.sky.held, set(), "the weather under the other sky is given back as well")
        self.assertEqual(game.zones[0].base, "Harmonica_Boss_Phase2", "the sky of the fight is not ours to change")

    # --- a clock that the game sets
    def test_a_mission_sets_the_clock(self) -> None:
        for guests in (0, 1):
            for clock in ("game", "speed"):
                with self.subTest(guests=guests, clock=clock):
                    game = self.game(guests=guests, time=0.35)               # the friend has just come: that was a case of its own
                    d = game.director
                    game.do(lambda clock=clock: d.set_clock(clock))
                    game.do(lambda: d.choose("rain"), 40)
                    game.sky.jump(0.85)           # deep night
                    game.run(1)
                    self.assertEqual(game.sky.weather[se.GRASS], "G_Rain_Medium", "the weather is back within a second")
                    self.assertLess(apart(game.sky.now, 0.85), 10, "the mission has its time")
                    game.run(8)
                    self.assertLess(apart(game.sky.light.seen[0], game.sky.now), 90, "and the world is as dark as the sky")
                    for friend in game.guests:
                        self.assertLess(apart(friend.light.seen[0], friend.now), 90)
                        self.assertLess(apart(friend.now, game.sky.now), 2)
                    game.run(60, 0.1)
                    self.assertFalse(clock == "game" and game.sky.bTimeOfDayPaused, "the clock goes on by itself again")

    def test_a_mission_while_a_story_or_speed_0_lets_the_clock_stand(self) -> None:
        """It then stands at the time of the mission, and its light would never have come."""
        for how in ("story", "speed"):
            game = self.game(time=0.35, guests=1)
            d = game.director
            if how == "speed":
                game.settings.day_speed.value = game.settings.night_speed.value = 0.0
                game.do(lambda: d.set_clock("speed"), 100)
            else:
                game.do(lambda: d.tell("summer_storm"), 100)
                d.teller._until = d.told + 1e6
                d.teller.time = game.part("daytime").StoryTime(stop=True)
                game.run(5)
            game.sky.jump(0.85)
            game.run(12)
            self.assertLess(apart(game.sky.now, 0.85), 10, how)
            for sky in (game.sky, *game.guests):
                self.assertLess(apart(sky.light.seen[0], sky.now), 90, how)

    def test_a_friend_without_the_file_after_two_missions(self) -> None:
        """The second time the mod only asked for the new weather again, which he does not know: he kept what the game had drawn."""
        game = self.game(guests=1)
        plain, _, under = game.part("likeness").LIKENESS["aurora"].split()[0].partition("@")
        base = under or se.GRASS
        game.do(lambda: game.director.choose("aurora"), 40)
        self.assertEqual(game.guests[0].weather[base], plain)
        for _ in range(3):
            game.sky.jump(0.8)
            game.run(0.7)
        game.sky._show(base, "G_Rain_Light")
        game.sky.ForceNetUpdate()
        game.run(9)
        self.assertEqual((game.sky.weather[base], game.guests[0].weather[base]), ("WTU_Aurora", plain))
        game.director.world._leapt_at = game.director.world._now             # and between the stand-in and the new one
        game.do(lambda: game.director.choose("snow"), 5)
        game.do(lambda: game.director.choose("aurora"), 0.4)
        self.assertEqual(game.sky.weather[base], plain)
        game.sky._show(base, "G_Rain_Light")
        game.sky.ForceNetUpdate()
        game.run(9)
        self.assertEqual((game.sky.weather[base], game.guests[0].weather[base]), ("WTU_Aurora", plain))

    def test_frozen_time_goes_before_a_mission(self) -> None:
        game = self.game(time=0.35)
        game.do(lambda: game.director.freeze(True), 3)
        game.sky.jump(0.85)
        game.run(10)
        self.assertLess(apart(game.sky.now, 0.35), 20)
        self.assertLess(apart(game.sky.light.seen[0], game.sky.now), 90)

    def test_the_way_out_knows_the_time_of_the_mission(self) -> None:
        """REMOVE THE MOD puts the clock where it would stand without the mod. That is the time the mission has set."""
        game = self.game(time=0.35)
        d = game.director
        game.do(lambda: d.set_hour(9.0), 5)
        game.sky.jump(0.85)
        game.run(20)
        game.package.take_out()
        game.run(2)
        self.assertLess(apart(game.sky.now, 0.85), 40)

    def test_nothing_of_ours_is_taken_for_a_leap(self) -> None:
        for seed in range(8):
            rng = random.Random(seed)
            game = self.game(time=rng.random(), guests=seed % 2)
            d, s = game.director, game.settings
            leaps = []
            real = d.world._leapt
            d.world._leapt = lambda real=real, leaps=leaps: leaps.append(1) or True if real() else False
            for _ in range(25):
                act = rng.choice((lambda: d.set_clock(rng.choice(("game", "speed", "real", "loop"))), lambda: d.freeze(rng.random() < 0.5), lambda: d.set_hour(rng.uniform(0, 24)),
                                  lambda: d.scrub(rng.choice((-1, 0, 0, 1))), lambda: d.drag(rng.choice((None, None, rng.uniform(0, 24)))), lambda: d.set_skip(rng.choice(("none", "night"))),
                                  lambda: d.tell(rng.choice(("rewind_day", "summer_storm", "slow_aurora"))), lambda: d.choose(rng.choice(("rain", "aurora", "red_night"))), d.reset,
                                  lambda: setattr(s.day_speed, "value", rng.choice((0, 0.1, 8, 60))), lambda: setattr(s.night_speed, "value", rng.choice((0.2, 30, 60)))))
                game.do(act, rng.choice((0.1, 1.0, 4.0)))
                what = rng.random()
                if what < 0.15 and not game.guests:
                    game.pause(3)
                elif what < 0.3:
                    game.hitch(rng.uniform(0.3, 4))
                elif what < 0.4:
                    game.photo_mode()
                    game.run(1.5)
                    game.photo_time(rng.uniform(0, 24))
                    game.run(1)
                    game.photo_ends()
                elif what < 0.5:
                    game.sky.bUseCinematicTimeOfDay = True
                    game.run(rng.uniform(0.2, 3))
                    game.sky.bUseCinematicTimeOfDay = False
                elif what < 0.55:
                    game.mod.disable()
                    game.run(rng.uniform(0.2, 9))
                    game.mod.enable()
            self.assertEqual(leaps, [], seed)

    def test_another_mod_that_sets_the_clock_all_the_time(self) -> None:
        """Both would ask for a new sky ten times a second."""
        game = self.game()
        game.do(lambda: game.director.choose("rain"), 5)
        asked, draws = len(game.sky.log), game.sky.draws
        for i in range(200):
            game.sky.jump((0.3 + i * 0.01) % 1.0)
            game.run(0.1)
        self.assertLess(game.sky.draws - draws - 200, 6)
        self.assertLess(len(game.sky.log) - asked, 40)


if __name__ == "__main__":
    unittest.main()
