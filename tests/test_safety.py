"""What must never happen, whatever the settings file, the game or a crash does.   python -I tests/test_safety.py"""

import ast
import io
import json
import random
import re
import sys
import tempfile
import unicodedata
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

SOURCES = sorted(se.MOD.rglob("*.py"))
# everything the mod may use. Whoever needs more has to add it here, and say in docs/how-it-works.md why
MODULES = {"__future__", "collections", "collections.abc", "ctypes", "dataclasses", "enum", "functools", "importlib", "json", "math", "mods_base", "os",
           "pathlib", "random", "time", "traceback", "typing", "unrealsdk", "unrealsdk.hooks", "unrealsdk.unreal"}
ONLY_FOR_UPDATES = {"re", "threading", "http.client", "ssl"}                 # one file asks GitHub, no other one may
OF_OS = {"replace"}
OF_CTYPES = {"c_uint8"}
NEVER = {"eval", "exec", "compile", "__import__", "open", "input", "breakpoint", "globals"}
JUNK = [None, True, False, 0, -1, 1, 3.7, 1e308, -1e308, float("nan"), float("inf"), -float("inf"), 2**200, "", "x" * 10_000, "nan", "clear",
        [], [None, 5, {}], ["clear"] * 400, {}, {"clear": "many"}, {"clear": float("nan"), "rain": 2**300, "x": 3}, {"look": ["clear"]},
        {"look": "clear", "left": float("nan"), "time": "noon", "frozen": float("inf")}, {"time": -5, "story": {"name": 7, "scene": -2}},
        ["summer_storm"] * 500, [["summer_storm"], {"summer_storm": True}, 10**400], {"drawn": ["rain", 10**400]}, {"drawn": [["rain"], True]}, {"drawn": {"rain": 3}, "held": "no"},
        {"story": {"name": "gold_rush", "scene": 10**9, "left": None}}, {"grass": 3, "snow": "no such weather", "desert": "heavy_rain"}]


class SafetyTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory()
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    # --- what the mod is able to do at all
    def test_it_uses_nothing_that_is_not_listed(self) -> None:
        """No network but the one question of updates.py, no other programs, no code out of data, no foreign memory: checked in the source, for
        every version."""
        for file in SOURCES:
            mine = MODULES | (ONLY_FOR_UPDATES if file.name == "updates.py" else set())
            of_os = OF_OS | ({"startfile"} if file.name == "updates.py" else set())
            for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
                where = f"{file.name}:{getattr(node, 'lineno', 0)}"
                if isinstance(node, ast.Import):
                    self.assertLessEqual({name.name for name in node.names}, mine, where)
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    self.assertIn(node.module, mine, where)
                    self.assertNotIn(node.module, ("os", "ctypes"), where)
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertFalse(node.func.id in NEVER and not (node.func.id == "globals" and file.name == "__init__.py"), where)
                elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in ("os", "ctypes"):
                    self.assertIn(node.attr, of_os if node.value.id == "os" else OF_CTYPES, where)

    def test_only_three_files_may_write_or_delete(self) -> None:
        """The settings (settings.py, carry_over.py) and taking the mod out (leaving.py). And only two read files: the settings, and the first bytes of
        the weather file."""
        changes = {"write_text", "write_bytes", "unlink", "rename", "rmdir", "mkdir", "touch", "chmod", "symlink_to", "hardlink_to", "open", "read_bytes", "read_text"}
        found = {(file.name, node.func.attr) for file in SOURCES for node in ast.walk(ast.parse(file.read_text(encoding="utf-8")))
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in changes
                 and not (isinstance(node.func.value, ast.Name) and node.func.value.id in ("window", "self"))}
        self.assertEqual(found, {("carry_over.py", "open"), ("carry_over.py", "write_text"), ("carry_over.py", "unlink"), ("settings.py", "read_text"), ("settings.py", "unlink"),
                                 ("leaving.py", "unlink"), ("game.py", "open")})
        self.assertIn('file.open("rb")', (se.MOD / "game.py").read_text(encoding="utf-8"))
        self.assertIn('file.open("rb")', (se.MOD / "carry_over.py").read_text(encoding="utf-8"))

    def test_what_is_loaded_by_name_is_a_fixed_choice(self) -> None:
        """Languages from a list of the mod, one font of the game. Nothing that stands in the settings file becomes a name to load."""
        places = [(file.name, ast.unparse(node)) for file in SOURCES for node in ast.walk(ast.parse(file.read_text(encoding="utf-8")))
                  if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in ("import_module", "load_package")]
        self.assertEqual(sorted(name for name, _call in places), ["__init__.py", "canvas.py"])
        self.assertIn("load_package(FONT)", str(places))
        game = se.Session(self.tmp)
        for value in ("../os", "os", "en.WORDS", None, 7, "Deutsch\n", ["Deutsch"]):
            game.settings.language.value = value
            game.director.speak()
            self.assertEqual(game.director.t.language, "en", value)
        self.assertEqual(game.part("words").tongue("../../os"), "en")

    def test_the_words_are_only_words(self) -> None:
        """They come from translators: no blanks but {0} and {1}, no markup, no letters that hide or turn others around."""
        game = se.Session(self.tmp)
        words = game.part("words")
        for language in words.LANGUAGES:
            for key, text in words.words_of(language).items():
                self.assertIsInstance(text, str)
                self.assertLessEqual(set(re.findall(r"{[^}]*}?|}", text)), {"{0}", "{1}"}, (language, key))
                self.assertFalse(set(text) & set("<>\\|\r\n\t"), (language, key))
                strange = {letter for letter in text if unicodedata.category(letter) in ("Cc", "Cf", "Co", "Cs", "Cn")} - {"\u200b"}
                self.assertEqual(strange, set(), (language, key))
        for file in (se.MOD / "words").glob("*.py"):                        # and a file of words holds nothing but words
            if file.name != "__init__.py":
                body = ast.parse(file.read_text(encoding="utf-8")).body
                self.assertEqual([type(node).__name__ for node in body], ["Expr", "Assign"], file.name)
                self.assertTrue(all(isinstance(node, ast.Constant) for node in (*body[1].value.keys, *body[1].value.values)), file.name)

    def test_one_place_writes_memory(self) -> None:
        places = [(file.name, node.lineno) for file in SOURCES for node in ast.walk(ast.parse(file.read_text(encoding="utf-8")))
                  if isinstance(node, ast.Attribute) and node.attr == "from_address"]
        self.assertEqual([name for name, _line in places], ["game.py"])

    def test_a_changed_download_is_noticed(self) -> None:
        sys.path.insert(0, str(se.ROOT / "pack"))
        import verify
        files = {file.relative_to(se.MOD.parent).as_posix(): file.read_bytes() for file in se.MOD.rglob("*") if file.is_file() and file.suffix != ".pyc"}

        def packed(content: dict[str, bytes]) -> bytes:
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as target:
                for name, data in content.items():
                    target.writestr(name, data)
            return out.getvalue()

        self.assertEqual(verify.differences(packed(files)), [])
        both = packed({"sdk_mods/weather_time_ultra.sdkmod": packed(files), "OakGame/Content/Paks/WeatherTimeUltra_999_P.pak": b""})
        self.assertEqual(verify.differences(both), [])
        large = {"sdk_mods/weather_time_ultra.sdkmod": packed(files), "OakGame/Content/Paks/WeatherTimeUltra_999_P.pak": bytes(12 * 1024 * 1024)}
        self.assertEqual(verify.differences(packed(large)), [], "the weather file has 5 MB since 0.17.0, and may grow")
        large["OakGame/Content/Paks/WeatherTimeUltra_999_P.pak"] = bytes(40 * 1024 * 1024)
        self.assertEqual(verify.differences(packed(large)), ["too big: OakGame/Content/Paks/WeatherTimeUltra_999_P.pak"])
        changed = {**files, "weather_time_ultra/game.py": files["weather_time_ultra/game.py"] + b"\nimport socket\n"}
        self.assertEqual(verify.differences(packed(changed)), ["different: weather_time_ultra/game.py"])
        self.assertEqual(verify.differences(packed({**files, "weather_time_ultra/json.py": b""})), ["not in the source: weather_time_ultra/json.py"])
        del changed["weather_time_ultra/game.py"]
        self.assertEqual(verify.differences(packed(changed)), ["missing in the package: weather_time_ultra/game.py"])

    # --- the settings file
    def test_any_nonsense_in_the_settings_is_survived(self) -> None:
        """The stand-ins of the game refuse numbers that are not finite or out of range, so nothing bad can reach it either."""
        for seed in range(40):
            with self.subTest(seed=seed):
                rng = random.Random(seed)
                game = se.Session(self.tmp, guests=1)
                s = game.settings
                for option in se.every_option(game.package):
                    kind = type(option).__name__
                    if kind == "HiddenOption" and rng.random() < 0.7:
                        option.value = rng.choice(JUNK)
                    elif kind == "SliderOption" and rng.random() < 0.7:              # what float() lets through
                        option.value = rng.choice([value for value in JUNK if isinstance(value, float)])
                    elif kind == "BoolOption":
                        option.value = rng.random() < 0.5
                    elif kind in ("SpinnerOption", "DropdownOption"):
                        option.value = rng.choice(option.choices)
                game.run(6)
                d = game.director
                for wish in (lambda: d.wish(d.rules.surprise()), d.toggle_freeze, lambda: d.tell(None), d.draw, lambda: d.wish(d.rules.time(d.other_half()))):
                    game.do(wish, 2)
                game.package.window.tab = rng.choice(game.part("pages").TABS)
                game.press("F2")
                game.run(1)
                self.assertTrue(game.package.window.is_open)
                game.tap("Escape")
                self.assertTrue(0.0 <= game.sky.now <= 1.0)
                self.assertTrue(all(0.0 <= s.number(o) <= 1000 for o in se.every_option(game.package) if type(o).__name__ == "SliderOption"))
                self.assertEqual(standins.ERRORS, [])

    def test_a_crash_while_saving_takes_no_settings_along(self) -> None:
        game = se.Session(self.tmp)
        game.run(2)
        game.do(lambda: game.director.choose("aurora"), 40)
        before = game.settings_path.read_bytes()
        self.assertIn(b"aurora", before)
        game.dies_while_saving = True
        with self.assertRaises(SystemExit):
            game.mod.save_settings()
        self.assertEqual(game.settings_path.read_bytes(), before)
        self.assertEqual([file.name for file in game.settings_path.parent.iterdir()], [game.settings_path.name])

    def test_a_file_that_is_held_is_written_the_old_way(self) -> None:
        game = se.Session(self.tmp)
        game.run(2)
        settings = game.part("settings")

        def held(*_args: object) -> None:
            raise PermissionError(13, "a virus scanner")

        real, settings.os = settings.os, se.Obj(replace=held)
        self.addCleanup(setattr, settings, "os", real)
        game.settings.minutes.value = 45
        game.mod.save_settings()
        self.assertEqual(json.loads(game.settings_path.read_text(encoding="utf-8"))["options"]["Weather"][game.settings.minutes.identifier], 45)
        self.assertEqual([file.name for file in game.settings_path.parent.iterdir()], [game.settings_path.name])

    def test_damaged_settings_do_not_switch_the_mod_off(self) -> None:
        for text in ("", "{", "[1, 2]", "\0" * 50):
            game = se.Session(self.tmp)
            game.settings_path.write_text(text, encoding="utf-8")
            self.assertFalse(game.settings.readable(game.settings_path), text)
        game.settings_path.write_text('{"enabled": false}', encoding="utf-8")
        self.assertTrue(game.settings.readable(game.settings_path), "switched off by the player: that counts")

    # --- objects the game throws away
    def test_a_region_that_is_unloaded_is_never_touched_again(self) -> None:
        """The world drops its regions while the host travels, at any moment: also between two looks of the mod."""
        for wait in (0.0, 0.05, 0.3, 0.7, 0.95):
            with self.subTest(wait=wait):
                game = se.Session(self.tmp, guests=1)
                game.settings.stories_on.value = False
                game.run(2)
                game.do(lambda: game.director.choose("heavy_rain"), 5)
                game.run(wait)
                gone = [zone for zone in game.zones if zone.Class.Name == "TimeOfDayVolume"]
                game.zones = [zone for zone in game.zones if zone not in gone]
                for zone in gone:
                    standins.free(zone)
                game.director.clock.go(0.7)       # a jump asks for every weather again, long before the next look
                game.run(5)
                self.assertEqual(game.sky.weather[se.GRASS], "G_Rain_Heavy")

    def test_a_map_that_goes_away_while_the_window_is_open(self) -> None:
        game = se.Session(self.tmp)
        game.run(2)
        game.press("F2")
        game.run(0.3)
        for widget in [w for shown in game.widgets for w in (*shown.all_children(), shown)]:
            standins.free(widget)
        game.widgets.clear()
        game.travel()
        game.run(2)
        self.assertFalse(game.package.window.is_open)
        game.press("F2")
        game.run(0.5)
        self.assertTrue(game.package.window.is_open)


if __name__ == "__main__":
    unittest.main()
