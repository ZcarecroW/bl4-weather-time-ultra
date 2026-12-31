"""Whoever takes the mod out has the game as it was: files, sky, clock, input. And while it is in, it writes one single file."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402
import surface  # noqa: E402

PAK = "OakGame/Content/Paks/WeatherTimeUltra_999_P.pak"
OWN = {"sdk_mods/weather_time_ultra.sdkmod", "sdk_mods/settings/weather_time_ultra.json", PAK}


class LeavingTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory()
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)
        for other in ("sdk_mods/settings/python-sdk.json", "sdk_mods/settings/weather.json", "sdk_mods/weather.sdkmod", "sdk_mods/mods_base/a.py",
                      "OakGame/Content/Paks/pakchunk0-Windows_0_P.pak", "OakGame/Content/Paks/zLess_Fog_999_P.pak"):
            (self.tmp / other).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp / other).write_text(other, encoding="utf-8")
        self.before = self.tree()

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def tree(self) -> dict[str, bytes]:
        return {file.relative_to(self.tmp).as_posix(): file.read_bytes() for file in self.tmp.rglob("*") if file.is_file()}

    def play(self, **named: object) -> se.Session:
        """An evening with everything the mod can do."""
        package = self.tmp / "sdk_mods" / "weather_time_ultra.sdkmod"
        package.write_bytes(b"zip")
        game = se.Session(self.tmp, guests=2, guest_file=True, **named)
        game.package.__file__ = str(package / "weather_time_ultra" / "__init__.py")
        self.begun = game._now
        game.run(2)
        d = game.director
        game.do(lambda: d.choose("vaporwave"), 12)
        game.do(lambda: d.choose("red_night"), 12)
        game.do(lambda: d.set_hour(22.0))
        game.do(d.toggle_freeze, 5)
        game.do(lambda: d.tell("two_fronts" if "two_fronts" in game.part("story_book").BOOK else None), 5)
        game.do(lambda: d.choose("aurora"), 5)
        self.assertTrue(game.sky.bases, "a sky for friends without the file")
        game.settings.veil.value = True
        game.run(25)
        self.assertTrue(all(friend.pc.enabled for friend in game.guests))
        game.do(lambda: d.rules.single("summer_storm", False).answer())
        game.do(lambda: d.rules.singles("madness", False).answer())
        return game

    def ask_twice(self, game: se.Session) -> None:
        game.press("F2")
        game.run(0.2)
        game.click("tab.settings")
        game.click("remove")
        self.assertTrue(self.tmp.joinpath("sdk_mods/weather_time_ultra.sdkmod").exists(), "one click is a question")
        game.run(1)                               # it is read first: a double click does not count
        game.click("remove.sure")

    def assert_as_before(self, game: se.Session) -> None:
        self.assertEqual(game.sky.held, set(), "no wish of ours goes on")
        drawn = {base: layer for base, layer in game.sky.weather.items() if base in game.sky.lots}           # when the clock went back
        for sky in (game.sky, *game.guests):
            self.assertFalse(sky.bTimeOfDayPaused)
            self.assertEqual({base: layer for base, layer in sky.weather.items() if layer}, drawn, "the game decides about the weather")
        self.assertFalse(any(friend.pc.enabled for friend in game.guests), "no colour stays on the screen of a friend")
        self.assertEqual(game.sky.materials, surface.SHIPPED, "the ground is the game's")
        for zone in game.zones:
            self.assertEqual(game.sky.bases.get(str(zone._get_address()), zone.StartLayer), zone.StartLayer)

    def test_it_writes_one_single_file(self) -> None:
        game = self.play()
        game.run(200)
        self.assertEqual(set(self.tree()) - set(self.before), OWN)
        self.assertEqual({name: data for name, data in self.tree().items() if name in self.before}, self.before)

    def test_removed_in_the_window_nothing_is_left(self) -> None:
        game = self.play()
        self.ask_twice(game)
        self.assertEqual(self.tree(), self.before)
        self.assertIn("Weather & Time Ultra is gone completely.", [w.text for w in se.drawn(game)])
        game.settings.language.save()             # what an open mod menu may still do
        game.run(20)
        game.settings.state.save()
        self.assertEqual(self.tree(), self.before, "nothing is written afterwards")
        self.assertFalse(game.listed)
        self.assertFalse(game.mod.is_enabled)
        self.assertEqual(se.drawn(game), [], "the last words go too")
        self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False))
        self.assert_as_before(game)

    def test_the_clock_stands_where_it_would_stand_without_the_mod(self) -> None:
        """So even the one word that the game writes into the save, the part of the day, is its own."""
        game = self.play()
        self.assertEqual(game.part("daytime").phase(game.sky.now), "Night", "the mod made it night")
        self.ask_twice(game)
        game.run(1)
        untouched = 0.3 + (game._now - self.begun) / 6730
        for sky in (game.sky, *game.guests):
            self.assertLess(abs(sky.now - untouched), 5 / 6730)
        self.assertEqual(game.part("daytime").phase(game.sky.now), "Day")

    def test_in_the_middle_of_a_boss_fight(self) -> None:
        """A base sky that a script has put over the map is not ours to take back; the weather below it is."""
        game = se.Session(self.tmp, sky="ToD_Harmonica", guests=1)
        game.do(lambda: game.director.choose("monsoon_dlc"), 5)
        game.swap("Harmonica_Boss_Phase2")
        game.sky.jump(0.6)
        game.run(5)
        game.package.take_out()
        game.run(20)
        self.assertEqual(game.sky.held, set())
        self.assertEqual(game.zones[0].base, "Harmonica_Boss_Phase2")
        self.assertFalse(game.sky.bTimeOfDayPaused)

    def test_a_file_the_game_holds_open_is_named(self) -> None:
        game = self.play()
        unlink = Path.unlink

        def locked(path: Path, missing_ok: bool = False) -> None:
            if path.suffix == ".pak":
                raise PermissionError(13, "in use")
            unlink(path, missing_ok=missing_ok)

        with mock.patch.object(Path, "unlink", locked):
            self.ask_twice(game)
        self.assertEqual(set(self.tree()) - set(self.before), {PAK})
        self.assertTrue(any("WeatherTimeUltra_999_P.pak" in w.text and "after closing" in w.text for w in se.drawn(game)))
        self.assertTrue(any("STILL THERE" in line and "WeatherTimeUltra_999_P.pak" in line for line in game.lines))

    def test_another_click_takes_the_question_back(self) -> None:
        game = self.play()
        game.press("F2")
        game.run(0.2)
        game.click("tab.settings")
        game.click("remove")
        game.click("resume")
        game.click("remove")
        self.assertEqual(set(self.tree()) - set(self.before), OWN)
        self.assertTrue(game.mod.is_enabled)

    def test_from_the_menu_of_the_sdk_even_when_switched_off(self) -> None:
        for on in (True, False):
            game = self.play()
            if not on:
                game.mod.disable()
            game.package.BUTTONS["remove"].on_press(None)
            game.run(20)
            self.assertEqual(self.tree(), self.before)
            self.assertFalse(game.listed)
            self.assertFalse(game.sky.bTimeOfDayPaused)

    def test_a_half_written_file_goes_too(self) -> None:
        """Left over when the computer went off while the settings were being saved."""
        game = self.play()
        game.settings_path.with_suffix(".new").write_text("{", encoding="utf-8")
        with mock.patch.object(game.mod, "save_settings", lambda: None):
            self.ask_twice(game)
        self.assertEqual(self.tree(), self.before)

    def test_only_its_own_names_are_ever_deleted(self) -> None:
        game = self.play()
        leaving = game.part("leaving")
        strangers = [self.tmp / "sdk_mods/weather.sdkmod", self.tmp / "OakGame/Content/Paks/zLess_Fog_999_P.pak"]
        self.assertEqual(leaving.delete(strangers), strangers)
        self.assertTrue(all(file.exists() for file in strangers))
        folder = self.tmp / "sdk_mods" / "weather_time_ultra"
        folder.mkdir()
        self.assertIsNone(leaving.own_package(str(folder / "__init__.py")), "somebody works on the mod there")


if __name__ == "__main__":
    unittest.main()
