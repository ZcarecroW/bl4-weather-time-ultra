"""Mistakes that a second reader found before 0.15.0: a clock that the game sets, rooms, a map without weathers of its own, words.

    python -I tests/test_fourth_look.py
"""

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


class FourthLookTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, stories: bool = False, base: str = "", **named: Any) -> se.Session:
        game = se.Session(self.tmp, **{"time": 0.4, **named})
        if base:
            game.zones[0].StartLayer = base
        game.settings.stories_on.value = stories
        game.run(2)
        return game

    @staticmethod
    def without_a_body(game: se.Session, seconds: float) -> None:
        pawn, game.pc.Pawn = game.pc.Pawn, None
        game.run(seconds, 0.1)
        game.pc.Pawn = pawn

    # --- a clock that the game sets
    def test_a_script_sets_time_and_weather(self) -> None:
        """The mod did the jump once more, and the weather that the script had set together with it was thrown out."""
        for guests in (0, 1):
            game = self.game(guests=guests)
            game.sky.jump(0.85)
            game.sky._show(se.GRASS, "G_Foggy")
            game.sky.held.add(se.GRASS)
            draws = game.sky.draws
            game.run(12)
            self.assertEqual((game.sky.weather[se.GRASS], game.sky.draws, se.GRASS in game.sky.held), ("G_Foggy", draws, True))
            self.assertLess(apart(game.sky.light.seen[0], game.sky.now), 90, "the light comes all the same")
            game.run(50, 0.1)
            self.assertFalse(game.sky.bTimeOfDayPaused, "as soon as the weather has come")
            draws = game.sky.draws
            game.package.take_out()
            game.run(3)
            if not guests:                        # with friends the mod had let it rest for a moment
                self.assertEqual(game.sky.draws, draws, "nothing to put back: the mod has never moved this clock")

    def test_a_host_without_a_body_is_no_mission(self) -> None:
        """Downed, in a long scene: the mod gets no turn, the clock goes on."""
        for seconds in (5, 25, 60, 200):
            game = self.game(guests=1)
            draws, weather = game.sky.draws, dict(game.sky.weather)
            self.without_a_body(game, seconds)
            game.run(3)
            self.assertEqual((game.sky.draws, game.sky.weather, game.sky.bTimeOfDayPaused), (draws, weather, False), seconds)
        game = self.game()
        self.without_a_body(game, 25)
        game.sky.jump(0.95)
        game.run(5)
        self.assertLess(apart(game.sky.light.seen[0], game.sky.now), 90, "but one that comes then is noticed")

    def test_the_way_out_knows_every_leap(self) -> None:
        def twice(game: se.Session) -> None:
            game.sky.jump(0.2)
            game.run(2)
            game.sky.jump(0.85)

        def in_a_scene(game: se.Session) -> None:
            game.sky.bUseCinematicTimeOfDay = True
            game.run(3)
            game.sky.jump(0.85)
            game.sky.TimeOfDay = 0.85
            game.run(3)
            game.sky.bUseCinematicTimeOfDay = False

        def as_a_scene_ends(game: se.Session) -> None:
            game.sky.bUseCinematicTimeOfDay = True
            game.run(3)
            game.sky.bUseCinematicTimeOfDay = False
            game.sky.jump(0.85)

        for mission in (twice, in_a_scene, as_a_scene_ends):
            with self.subTest(mission=mission.__name__):
                game = self.game(time=0.35)
                game.do(lambda game=game: game.director.set_hour(9.0), 8)
                mission(game)
                game.run(20)
                game.package.take_out()
                game.run(2)
                self.assertLess(apart(game.sky.now, 0.85), 40, "not back to before the mission: the save keeps the part of the day")

    def test_a_mission_while_the_sky_leans(self) -> None:
        game = self.game(time=0.35, guests=1)
        d = game.director
        game.settings.day_speed.value = game.settings.night_speed.value = 0.0
        game.do(lambda: d.set_clock("speed"), 60)
        game.do(lambda: d.choose("rain"), 12)
        self.assertGreater(d.world._lead, 0.0)
        game.sky.jump(0.85)
        game.run(6)
        self.assertLess(apart(game.guests[0].light.seen[0], game.guests[0].now), 90)

    # --- rooms, and maps without weather
    def test_world_logic_in_a_room_says_what_it_takes(self) -> None:
        game = self.game(sky="ToD_Cowbell_P", base="VotD_Vault")
        d = game.director
        game.settings.world_logic.value = False
        game.do(lambda: d.choose("heavy_snow"), 3)
        self.assertEqual(game.sky.weather, {"VotD_Vault": "V_Snow_Heavy"}, "without it the weathers of the map work in its rooms, too")
        self.assertEqual([c.text for c in d.rules.logic(True).changes], [game.word("change.logic_look", game.word("look.heavy_snow"), game.word("own_weather"))])

    def test_no_story_where_nothing_can_be_seen(self) -> None:
        for sky, base, file in (("ToD_Viola_P", "Viola_Cove_Sunrise", False), ("ToD_Tuba", "Tuba_Default_Cycle", False), ("ToD_UpperCity", "UpperCity_Sunset", True),
                                ("ToD_Banjo", HOUSE, True)):
            with self.subTest(sky=sky):
                game = self.game(stories=True, sky=sky, base=base, file=file)
                d = game.director
                d._story_at = 0.0
                game.run(65, 0.1)
                self.assertFalse(d.teller.telling)
                why = game.word("here.hall" if base == HOUSE else "here.nothing")
                self.assertEqual(d.rules.waits("stories"), [(game.word("wait.no_sky", why), "", None)])
                game.press("F2")
                game.run(0.5)
                game.click("tab.stories")
                game.click("story.summer_storm")
                game.run(0.5)
                self.assertIn(why, game.package.window._said, "whoever starts one by hand hears why he sees nothing")
        game = self.game(stories=True, sky="ToD_Tuba", base="Tuba_Default_Cycle")
        game.director._story_at = 0.0
        game.run(2)
        self.assertTrue(game.director.teller.telling, "with the weather file there is something to see")

    # --- words
    def test_nobody_reads_the_name_of_a_layer(self) -> None:
        game = self.game()
        d, catalog = game.director, game.part("catalog")
        layers = {layer for sky in catalog.SKIES.values() for layer in sky if layer not in ("Monsoon", "Volcano")} | se.new_layers()
        for sky in catalog.SKIES:
            for climate in ("grass", "snow", "desert", "crater", "hall") if sky == catalog.WORLD else (catalog.climate_of(sky, ""), "hall"):
                for look in catalog.LOOKS:
                    for logic in (True, False):
                        for file in (True, False):
                            shown = catalog.resolve(look, sky, climate, logic, file)
                            for words in (d.shown_name(shown), d.layer_name(shown.plain) if shown is not None else ""):
                                self.assertNotIn(words, layers, (sky, climate, look, logic, file))

    def test_who_sees_the_rain_that_comes_out_of_the_file(self) -> None:
        game = self.game(sky="ToD_Viola_P", base="Viola_Cove_Sunrise", guests=1)
        pages, looks = game.part("pages"), game.part("catalog").LOOKS
        game.press("F2")
        game.run(0.5)
        window = game.package.window
        _title, body = window._about_look(looks["rain"])()
        self.assertIn(game.word("seen.file", game.word("own_weather")), body)
        self.assertEqual(window._stripe(looks["rain"], window._shown("rain")), pages.FILE)
        game = self.game(sky="ToD_Viola_P", base="Viola_Cove_Sunrise", file=False)
        game.press("F2")
        game.run(0.5)
        self.assertNotIn(game.word("seen.all"), game.package.window._about_look(looks["rain"])()[1])


if __name__ == "__main__":
    unittest.main()
