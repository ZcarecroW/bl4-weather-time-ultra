"""Settings of older versions, moved, misspelt and damaged ones.   python -I tests/test_carry_over.py

``old_settings`` holds the file that each version left behind when a player had changed everything (made with that version itself). A new version
that changes a name, a limit or a choice has to add a step to carry_over.STEPS, or the test with those files fails."""

import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

FILES = {file.stem: file for file in (Path(__file__).resolve().parent / "old_settings").glob("*.json")}
OLD = [FILES[version] for version in sorted(FILES, key=lambda name: [int(part) for part in name.split(".")])]
NONE = FILES["0.15.0"]                            # here the player wanted no quiet minutes
QUIET, SWITCH = "Quiet time between stories (minutes)", "Quiet stretches between stories"
GONE = {"Weather", "Time of day", "Remove the mod"}                 # up to 0.11.0: two lists in the SDK's menu that asked for something at once and kept nothing; and a group of buttons


def flat(tree: dict[str, Any], names: set[str]) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for name, value in tree.items():
        found |= {name: value} if name in names or not isinstance(value, dict) else flat(value, names)
    return found


class CarryOverTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory()
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def start(self, text: str | None) -> tuple[se.Session, dict[str, Any]]:
        """The game starts with this file. The mod and its settings, before anything else happens."""
        game = se.Session(self.tmp, settings=text)
        return game, {option.identifier: option.value for option in se.every_option(game.package)}

    def file(self, game: se.Session) -> dict[str, Any]:
        return json.loads(game.settings_path.read_text(encoding="utf-8"))

    # --- every version there ever was
    def test_nothing_is_lost_from_any_version(self) -> None:
        self.assertGreaterEqual(len(OLD), 8)
        for source in OLD:
            with self.subTest(source.stem):
                before = json.loads(source.read_text(encoding="utf-8"))
                game, now = self.start(source.read_text(encoding="utf-8"))
                old = {name: value for name, value in flat(before["options"], set(now)).items() if name not in GONE}
                self.assertLessEqual(set(old), set(now))
                for name in set(old) - {QUIET, SWITCH, "state", "format"}:
                    self.assertEqual(now[name], old[name], name)
                none = not old[QUIET] or not old.get(SWITCH, True)
                self.assertEqual(now[SWITCH], not none, "no quiet minutes: no quiet stretches")
                self.assertEqual(now[QUIET], old[QUIET] or 17)
                self.assertEqual(now["format"], game.part("carry_over").FORMAT)
                self.assertEqual({bind.identifier: bind.key for bind in game.mod.keybinds} | before["keybinds"],
                                 {bind.identifier: bind.key for bind in game.mod.keybinds})
                self.assertTrue(game.mod.is_enabled)
                self.assertEqual(game.settings.silent(), set(old.get("stories_off", [])))
                game.run(30)

    def test_each_one_is_changed_once(self) -> None:
        """After that the file is one of this version: the next start does not touch it."""
        for source in OLD:
            game, first = self.start(source.read_text(encoding="utf-8"))
            text = game.settings_path.read_text(encoding="utf-8")
            again, second = self.start(text)
            self.assertEqual((again.mod.carried, first), ((), second), source.stem)

    def test_quiet_stretches_can_be_wanted_again(self) -> None:
        """The step for "0 minutes" counts once, not at every start."""
        game, _now = self.start(NONE.read_text(encoding="utf-8"))
        self.assertFalse(game.settings.quiet_on.value)
        game.settings.put(game.settings.quiet_on, True)
        _again, now = self.start(game.settings_path.read_text(encoding="utf-8"))
        self.assertTrue(now[SWITCH])

    def test_own_settings_are_left_alone(self) -> None:
        """The usual start: no file is written before the SDK reads, and nothing is said."""
        game, _now = self.start("{}")
        game.settings.put(game.settings.minutes, 45)
        text = game.settings_path.read_text(encoding="utf-8")
        carry = game.part("carry_over")
        writes: list[Any] = []
        carry.write, own = (lambda *args: writes.append(args) or True), carry.write
        self.addCleanup(setattr, carry, "write", own)
        self.assertEqual(carry.carry_over(game.settings_path, game.mod.options, [bind.identifier for bind in game.mod.keybinds]), ([], None))
        self.assertEqual((writes, game.settings_path.read_text(encoding="utf-8")), ([], text))

    def test_the_first_start_has_nothing_to_carry(self) -> None:
        game = se.Session(self.tmp, has_settings=False)
        self.assertEqual(game.mod.carried, ())
        self.assertTrue(game.mod.is_enabled)

    def test_a_file_of_a_later_version(self) -> None:
        """Somebody goes back to this one: what it knows counts, the rest is not its business."""
        text = json.dumps({"options": {"Weather": {"Keep a chosen weather (minutes)": 45, "Something new": 3}, "New page": {"A": [1]}, "format": 99}, "enabled": True})
        game, now = self.start(text)
        self.assertEqual((now["Keep a chosen weather (minutes)"], now["format"]), (45, game.part("carry_over").FORMAT))
        self.assertEqual(now[SWITCH], True)

    # --- by name and kind
    def test_an_option_that_has_moved_is_found(self) -> None:
        """The SDK looks for it only in the group where it stands now."""
        text = json.dumps({"options": {"Elsewhere": {"Deeper": {"Freeze time": True}}, "Lottery": {"Weather stories": False}}, "enabled": True})
        _game, now = self.start(text)
        self.assertEqual((now["Freeze time"], now["Weather stories"]), (True, False))

    def test_values_are_made_to_fit(self) -> None:
        for name, value, becomes in (
                ("Keep a chosen weather (minutes)", 100_000, 180), ("Keep a chosen weather (minutes)", "45", 45), ("Speed of the day", "2,5", 2.5),
                ("Speed of the day", float("nan"), 1.0), ("Speed of the day", None, 1.0), ("Speed of the day", [3], 1.0), ("Speed of the day", 10**400, 1.0),
                ("Freeze time", "true", True), ("Freeze time", "off", False), ("Freeze time", 1, True), ("Freeze time", {"a": 1}, False), ("Clock", "own speed", "Own speed"),
                ("Clock", "Sundial", "The game's clock"), ("Clock", 7, "The game's clock"), ("Language", " deutsch ", "Deutsch"), ("favourites", "aurora", None),
                ("state", [1, 2], {}), ("lottery_tickets", None, None), ("format", "two", 1), ("format", True, 1)):
            game, now = self.start(json.dumps({"options": {name: value}, "enabled": True}))
            usual = {option.identifier: option.default_value for option in se.every_option(game.package)}
            if name != "state":
                self.assertEqual(now[name], usual[name] if becomes is None else becomes, (name, value))
            game.run(3)

    def test_the_right_group_wins(self) -> None:
        text = json.dumps({"options": {"Old page": {"Freeze time": True}, "Time": {"Freeze time": False}, "Weather": {"Clock": "Own speed"}}, "enabled": True})
        _game, now = self.start(text)
        self.assertEqual((now["Freeze time"], now["Clock"]), (False, "Own speed"))

    def test_no_quiet_minutes_as_a_word(self) -> None:
        for none in ("0", " 0,0 ", 0, 0.0):
            _game, now = self.start(json.dumps({"options": {"Stories": {QUIET: none}}, "enabled": True}))
            self.assertEqual((now[SWITCH], now[QUIET]), (False, 17), none)

    # --- damaged
    @staticmethod
    def names(game: se.Session) -> list[str]:
        return [*(option.identifier for option in se.every_option(game.package)), *(bind.identifier for bind in game.mod.keybinds), "enabled"]

    def test_a_file_that_a_crash_has_cut_off(self) -> None:
        """At every single place: what stands before it is saved, the mod is on, and nothing raises."""
        whole = OLD[-1].read_text(encoding="utf-8")
        game, _now = self.start("{}")
        carry, options, keys, names = game.part("carry_over"), list(game.mod.options), [bind.identifier for bind in game.mod.keybinds], self.names(game)
        known = {option.identifier for option in se.every_option(game.package)}
        complete = flat(json.loads(whole)["options"], known)
        path = self.tmp / "cut.json"
        for cut in range(2, len(whole) - 2, 5):
            path.write_text(whole[:cut], encoding="utf-8", newline="\n")
            found = carry.read(path, names)
            if found is None:
                self.assertLess(cut, 120)
                continue
            content, _said = carry.bring_up_to_date(*found[:2], options, keys)
            self.assertIs(content["enabled"], True)
            saved = flat(content["options"], known)
            for name, value in complete.items():
                if name in (QUIET, SWITCH, "format"):
                    continue
                if name in saved:                 # never half a number or half a word
                    self.assertEqual(saved[name], value, (cut, name))
                elif not isinstance(value, (dict, list)):
                    self.assertNotIn(f'"{name}": {json.dumps(value)},', whole[:cut], (cut, name))
        game, now = self.start(whole[:len(whole) // 2])
        self.assertTrue(game.mod.is_enabled)
        self.assertIn("the file was damaged: what could be read of it counts", game.mod.carried[0])
        self.assertEqual(now["Keep a chosen weather (minutes)"], complete["Keep a chosen weather (minutes)"])

    def test_a_slip_while_editing_by_hand(self) -> None:
        """A comma too much or too few: the SDK throws the whole file away. Here only that line can be lost, and lists and tables never with it."""
        whole = OLD[-1].read_text(encoding="utf-8")
        lines = whole.splitlines()
        for layout in ("lines", "one line"):
            for wrong in (3, 8, 15, 20):
                for slip in (lambda line: line.replace(",", ""), lambda line: line + ",", lambda line: line.replace(":", ""), lambda _line: "oops"):
                    text = ("\n" if layout == "lines" else " ").join([*lines[:wrong], slip(lines[wrong]), *lines[wrong + 1:]])
                    game, now = self.start(text)
                    self.assertTrue(game.mod.is_enabled)
                    lost = [name for name, value in flat(json.loads(whole)["options"], set(now)).items()
                            if name not in (QUIET, SWITCH, "format", "state", "Remove the mod") and name not in GONE and now[name] != value]
                    self.assertLessEqual(len(lost), 1, (wrong, lines[wrong], lost))
                    self.assertEqual([bind.key for bind in game.mod.keybinds if bind.identifier == "Open the window"], ["F7"])

    def test_a_whole_file_that_the_sdk_cannot_read(self) -> None:
        """Windows Notepad can put three bytes before the text ("UTF-8 with BOM"), and other editors write letters as they are. With the settings of
        this very version, in which nothing else has to be done."""
        game, _now = self.start(OLD[-1].read_text(encoding="utf-8"))
        game.settings.put(game.settings.minutes, 45)
        own = game.settings_path.read_text(encoding="utf-8")
        for text in ("\ufeff" + own, own.replace(json.dumps(game.settings.language.value)[1:-1], "Русский"), own.replace(json.dumps(game.settings.language.value)[1:-1], "日本語 (Japanese)")):
            again, now = self.start(text)
            self.assertEqual((now["Keep a chosen weather (minutes)"], now["favourites"]), (45, game.settings.favourites.value))
            self.assertIn(now["Language"], (game.settings.language.value, "Русский", "日本語 (Japanese)"))
            self.assertEqual(now["Language"], json.loads(text.lstrip("\ufeff"))["options"]["General"]["Language"])
            self.assertTrue(again.settings_path.read_bytes().isascii())
            self.assertFalse(again.mod.damaged)
        text = "\ufeff" + json.dumps({"options": {"Time": {"Freeze time": True}}, "enabled": False})
        game, now = self.start(text)
        self.assertTrue(now["Freeze time"])
        self.assertFalse(game.mod.by_itself, "switched off by the player: that stays")

    def test_other_ways_of_saving_a_text(self) -> None:
        """What the editors of Windows call UTF-16 and ANSI."""
        game, _now = self.start(OLD[-1].read_text(encoding="utf-8"))
        own = game.settings_path.read_text(encoding="utf-8")
        text = own.replace(json.dumps(game.settings.language.value)[1:-1], "Français")
        for encoding in ("utf-16", "cp1252", "utf-8", "utf-8-sig"):
            game.settings_path.write_bytes(text.encode(encoding))
            again, now = self.start(None)
            self.assertEqual((now["Language"], now["favourites"], again.mod.damaged), ("Français", game.settings.favourites.value, False), encoding)
            self.assertTrue(again.settings_path.read_bytes().isascii())

    def test_files_made_to_block_the_start(self) -> None:
        import time
        game, _now = self.start("{}")
        carry, names = game.part("carry_over"), self.names(game)
        path = self.tmp / "hostile.json"
        begin = time.perf_counter()
        for text in ("[" * 15_000 + "1," * 200_000 + "x", "[" * 5_000_000, '{"options": ' * 100_000, '"Freeze time": ' * 60_000, '"Freeze time":' + " " * 300_000 + "1",
                     "\n".join('"a": 1,' for _ in range(140_000)), '{"options": {"Speed of the day": ' + "9" * 150_000 + "}}", '{"state": ' + "[" * 100_000, '"' * 200_000,
                     json.dumps(dict.fromkeys(names, "[" * 3000))):
            path.write_text(text, encoding="utf-8")
            if (found := carry.read(path, names)) is not None:
                carry.bring_up_to_date(*found[:2], game.mod.options, [bind.identifier for bind in game.mod.keybinds])
        self.assertLess(time.perf_counter() - begin, 3.0, "ten of them")

    def test_a_number_that_python_refuses(self) -> None:
        """More than 4,300 digits: another kind of error than wrong JSON, and only this value is lost."""
        text = OLD[-1].read_text(encoding="utf-8").replace('"Speed of the night": ', '"Speed of the night": ' + "7" * 5000)
        game, now = self.start(text)
        self.assertEqual((now["Speed of the night"], now["favourites"]), (1.0, ["noir", "aurora", "blood_moon", "snow"]))
        self.assertFalse(game.mod.damaged)

    def test_rubbish_is_no_file(self) -> None:
        for text in ("", " ", "null", "[]", "7", '"x"', "\x00" * 50, "{" * 100_000, "[" * 100_000, '{"a":' * 50_000, "MZ\x90\x00", "{'options': 1}", '{"options": 7}',
                     '{"options": {"Time": 3}, "keybinds": 5, "enabled": {}}', '{"keybinds": {"Open the window": 7, "Day / night": ["x"]}}'):
            game, now = self.start(text)
            game.run(2)
            self.assertEqual(now["Freeze time"], False, text[:40])
            self.assertEqual(game.mod.keybinds[0].key, "F2", text[:40])
            self.assertTrue(game.mod.is_enabled, text[:40])
            standins.ERRORS.clear()

    def test_random_damage(self) -> None:
        """Bytes changed, taken out and doubled: it always ends with a mod that runs."""
        rng = random.Random(170)
        game, _now = self.start("{}")
        carry, options, keys = game.part("carry_over"), list(game.mod.options), [bind.identifier for bind in game.mod.keybinds]
        path, names = self.tmp / "hurt.json", self.names(game)
        for _ in range(400):
            text = bytearray(rng.choice(OLD).read_bytes())
            for _hit in range(rng.randint(1, 6)):
                at, much = rng.randrange(len(text)), rng.randint(1, 30)
                text[at:at + much] = rng.choice((b"", bytes(rng.randrange(256) for _ in range(much)), bytes(text[at:at + much]) * 2))
            path.write_bytes(bytes(text))
            if (found := carry.read(path, names)) is None:
                continue
            content, _said = carry.bring_up_to_date(*found[:2], options, keys)
            again = carry.bring_up_to_date(json.loads(json.dumps(content)), True, options, keys)
            self.assertEqual(again, (content, []), "what comes out needs nothing more")

    # --- the file itself
    def test_a_file_that_cannot_be_written(self) -> None:
        """Read-only: the values count all the same, and the file stays as it is."""
        text = OLD[0].read_text(encoding="utf-8")
        import os
        real = os.replace
        self.addCleanup(setattr, os, "replace", real)

        def refuse(*_paths: Any) -> None:
            raise PermissionError
        os.replace = refuse
        game, now = self.start(text)
        self.assertEqual(now["Freeze time"], flat(json.loads(text)["options"], set(now))["Freeze time"])
        self.assertEqual((now[SWITCH], now[QUIET]), (False, 17))
        self.assertIn("cannot be written", game.mod.carried[-1])
        self.assertFalse(game.settings_path.with_suffix(".new").exists())
        for on in (True, False):                  # damaged and read-only: the keys and whether the mod is on count, too
            game, now = self.start(text.replace('"enabled": true', f'"enabled": {json.dumps(on)}').replace("{", "{,", 1))
            self.assertEqual((now["Freeze time"], game.mod.keybinds[0].key, game.mod.by_itself), (True, "F7", on))

    def test_it_writes_no_other_file(self) -> None:
        for source in OLD:
            game, _now = self.start(source.read_text(encoding="utf-8"))
            self.assertEqual([file.name for file in game.settings_path.parent.iterdir()], ["weather_time_ultra.json"])

    def test_the_report_says_what_was_done(self) -> None:
        game, _now = self.start(NONE.read_text(encoding="utf-8"))
        self.assertIn("settings taken over: 0 quiet minutes are now the switch for quiet stretches: off", game.package.report())

    # --- the other file that is easily forgotten when updating
    def test_a_weather_file_of_another_version(self) -> None:
        """Whoever replaces the mod and forgets the weather file is told so, once per start and on the settings page, and nothing else changes."""
        pak = self.tmp / "OakGame" / "Content" / "Paks" / "WeatherTimeUltra_999_P.pak"
        other_content = se.RIGHT_FILE[:28] + bytes(20) + se.RIGHT_FILE[48:]
        for content, beside, says in ((se.RIGHT_FILE, False, "file.yes"), (other_content, False, "file.old"), (b"", False, "file.old"), (se.RIGHT_FILE, True, "file.old"), (None, False, "file.no")):
            with self.subTest(content=content, beside=beside):
                game = se.Session(self.tmp, settings=FILES["0.16.0"].read_text(encoding="utf-8").replace('"None"', '"My own actions"'), file=content is not None)
                if content is not None:
                    pak.write_bytes(content)
                other = pak.with_name("WeatherTimeUltra_old.pak")
                other.write_bytes(b"x") if beside else other.unlink(missing_ok=True)
                game.settings.language.value = "English"
                shown: list[str] = []
                game.package.canvas.notice, real = (lambda _pc, text, _seconds: shown.append(text)), game.package.canvas.notice
                self.addCleanup(setattr, game.package.canvas, "notice", real)
                game.run(3)
                d = game.director
                self.assertEqual(d.file_says, says)
                self.assertEqual(sum(d.t("file.old") in text for text in shown), says == "file.old", shown)
                self.assertEqual(any("OF ANOTHER VERSION" in line for line in game.package.report()), says == "file.old")
                game.do(lambda d=d: d.choose("aurora"), 30)
                self.assertEqual(game.sky.weather[se.GRASS] == "WTU_Aurora", content is not None, "what is there is used all the same")
                other.unlink(missing_ok=True)

    # --- weathers whose light breathes
    def test_rewinding_never_makes_a_weather_flicker(self) -> None:
        """At the highest speed the player can set, six hours a second, the light would change nine times a second."""
        for look, gentle, region, x in (("oil_rainbow", True, "", 0.0), ("heavy_rain", False, "", 0.0), ("oil_rainbow", True, "grass", 0.0), ("thunder_fury", True, "", 1000.0)):
            game = se.Session(self.tmp, settings=json.dumps({"options": {"Time": {"Rewind and fast forward (hours per second)": 6.0}, "Stories": {"Weather stories": False}}, "enabled": True}), time=0.2)
            d = game.director
            game.stand(x)                         # in the mountains a thunderstorm is a snowstorm that breathes
            game.do(lambda d=d, look=look, region=region: d.choose(look, region) if region else d.choose(look), 30)
            before = game.sky.now
            game.package.SCRUB_KEYS[1].key = "K"
            game.held.add("K")                    # the player holds the key down
            d.scrub(1)
            quickest = 0.0
            for _ in range(12):
                before = game.sky.now
                game.run(0.5, 0.02)
                quickest = max(quickest, ((game.sky.now - before) % 1.0) * se.DAY / 0.5 / 180.0)
            self.assertEqual(quickest < 3.1, gentle, (look, quickest, "changes a second"))


if __name__ == "__main__":
    unittest.main()
