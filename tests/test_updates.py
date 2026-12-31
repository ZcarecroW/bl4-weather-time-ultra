"""Is there a newer version? One question to one address, only after a click, and whatever comes back can do no harm.

    python -I tests/test_updates.py             nothing here touches the real network
    python -I tests/test_updates.py --really    asks GitHub once, as the button does
"""

import ast
import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

SOURCE = (se.MOD / "updates.py").read_text(encoding="utf-8")
RUBBISH = (b"", b"{", b"null", b"[]", b"{}", b"[1, null, []]", b"\xff\xfe\x00", b"[" * 100_000, json.dumps({"message": "API rate limit exceeded"}).encode(),
           se.releases("nightly", "v1", "1.2", "v1.2.3.4", "v1.2.3-alpha\n", "v99999.0.0", "v1.2.3; calc.exe", "v\u0661.2.3", ""),
           b'[{"tag_name": "v9.9.9", "draft": true}, {"tag_name": ["v9.9.9"], "draft": false}, {"tag_name": "v9.9.9"}]')


class UpdatesTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def page(self, answer: Any, own: str = "0.16.0") -> se.Session:
        game = se.Session(self.tmp)
        game.mod.version, game.github = own, answer
        game.run(2)
        game.press("F2")
        game.run(0.5)
        game.click("tab.settings")
        game.run(1)
        return game

    @staticmethod
    def shows(game: se.Session, text: str) -> bool:
        joined = " ".join(" ".join(seat.text.split()) for seats in game.package.window.overlay.sheets["settings"]._seats.values() for seat in seats
                          if seat.shown and getattr(seat, "text", ""))
        return " ".join(text.split()) in joined

    # --- what the player sees
    def test_nothing_is_asked_without_a_click(self) -> None:
        game = self.page(se.releases("v9.0.0"))
        for tab in ("start", "weather", "stories", "lottery", "time", "settings"):
            game.click("tab." + tab)
            game.run(3)
        self.assertEqual((game.asked, game.pages), (0, []))
        self.assertTrue(self.shows(game, game.word("update.own", "0.16.0")))

    def test_the_three_answers(self) -> None:
        for answer, key, state in ((se.releases("v0.17.0-alpha", "v0.16.0-alpha"), "newer", "0.17.0-alpha"), (se.releases("v0.16.0-alpha"), "newest", "0.16.0-alpha"),
                                   (se.releases("v0.15.0-alpha"), "newest", "0.15.0-alpha")):
            game = self.page(answer)
            game.click("update")
            game.run(1)
            updates = game.package.window.updates
            self.assertEqual((updates.state, updates.found, game.asked), (key, state, 1))
            self.assertTrue(self.shows(game, game.word("update." + key, state, "0.16.0")), key)

    def test_no_connection(self) -> None:
        game = self.page(TimeoutError("timed out"))
        game.click("update")
        game.run(1)
        self.assertTrue(self.shows(game, game.word("update.failed")))
        self.assertEqual(len(standins.ERRORS), 1, "one entry in the log for whoever asks why")
        standins.ERRORS.clear()
        game.github = se.releases("v0.17.0-alpha")
        game.click("update")                      # at once once more: that is what one does
        game.run(1)
        self.assertEqual((game.package.window.updates.state, game.asked), ("newer", 2))

    def test_many_clicks_are_one_question(self) -> None:
        game = self.page(se.releases("v0.17.0"))
        for _ in range(12):
            game.click("update")
            game.run(1)
        self.assertEqual(game.asked, 1)
        game.run(60)
        game.click("update")
        self.assertEqual(game.asked, 2)

    def test_the_page_is_always_the_same(self) -> None:
        for answer in (se.releases("v0.17.0"), se.releases("v0.16.0"), OSError("no")):
            game = self.page(answer)
            game.click("update")
            game.run(1)
            game.click("update.page")
            self.assertEqual(game.pages, ["https://github.com/ZcarecroW/bl4-weather-time-ultra/releases"])
        standins.ERRORS.clear()

    # --- what comes from outside
    def test_rubbish_is_no_answer(self) -> None:
        for data in RUBBISH:
            game = self.page(data)
            game.click("update")
            game.run(1)
            self.assertEqual(game.package.window.updates.state, "failed", data[:60])
            self.assertTrue(game.package.window.is_open)
        standins.ERRORS.clear()

    def test_only_numbers_get_through(self) -> None:
        updates = self.page(b"").part("updates")
        data = json.loads(se.releases("v0.9.0-alpha", "v0.10.0-alpha", "v0.10.0-<b>", "v0.2.99"))
        for release in data:
            release |= {"name": "<script>", "html_url": "https://evil.example/x.exe", "body": "run me"}
        self.assertEqual(updates.newest(json.dumps(data).encode()), ((0, 10, 0), "0.10.0-alpha"), "ten is more than nine")
        self.assertEqual([updates.number_of(text) for text in ("0.16.0", "test", "")], [(0, 16, 0), (0, 0, 0), (0, 0, 0)])

    def test_the_connection(self) -> None:
        """https with certificates checked, one host, no way to another one, a limit for time and size."""
        game = self.page(b"")
        updates, seen = game.part("updates"), {}

        class Connection:
            status, body = 200, se.releases("v1.0.0")

            def __init__(self, host: str, timeout: float, context: Any) -> None:
                seen.update(host=host, timeout=timeout, context=context, closed=False)

            def request(self, *asked: Any, headers: dict[str, str]) -> None:
                seen.update(asked=asked, headers=headers)

            def getresponse(self) -> Any:
                return se.Obj(status=self.status, read=lambda most: self.body[:most])

            def close(self) -> None:
                seen["closed"] = True

        fetch = game.real_updates["fetch"]
        with mock.patch("http.client.HTTPSConnection", Connection):
            self.assertEqual(fetch(), Connection.body)
            self.assertEqual((seen["host"], seen["asked"][0], seen["closed"]), ("api.github.com", "GET", True))
            self.assertTrue(seen["context"].check_hostname and seen["context"].verify_mode.name == "CERT_REQUIRED")
            self.assertLessEqual(seen["timeout"], 10)
            self.assertEqual(set(seen["headers"]), {"User-Agent", "Accept"}, "nothing about the player")
            self.assertEqual(seen["headers"]["User-Agent"], "weather_time_ultra")
            for Connection.status, Connection.body in ((302, b""), (403, b""), (500, b""), (200, b"x" * (updates.MOST + 5))):
                seen["closed"] = False
                self.assertRaises(OSError, fetch)
                self.assertTrue(seen["closed"])

    def test_the_file_has_no_other_address(self) -> None:
        texts = [node.value for node in ast.walk(ast.parse(SOURCE)) if isinstance(node, ast.Constant) and isinstance(node.value, str)]
        self.assertEqual([text for text in texts if "://" in text], ["https://github.com/ZcarecroW/bl4-weather-time-ultra/releases"])
        calls = [ast.unparse(node) for node in ast.walk(ast.parse(SOURCE)) if isinstance(node, ast.Call) and "startfile" in ast.unparse(node.func)]
        self.assertEqual(calls, ["os.startfile(PAGE)"])
        self.assertNotIn("unrealsdk", SOURCE.partition('"""')[2].partition('"""')[2], "the thread must not touch the game")

    # --- beside the game
    def threaded(self, fetch: Any) -> tuple[se.Session, Any]:
        game = self.page(b"")
        updates = game.part("updates")
        updates.threading, updates.fetch = threading, fetch
        return game, game.package.window.updates

    def test_the_game_does_not_wait(self) -> None:
        go = threading.Event()
        self.addCleanup(go.set)
        game, updates = self.threaded(lambda: (go.wait(20), se.releases("v0.17.0"))[1])
        begun = time.perf_counter()
        game.click("update")
        game.run(1)
        self.assertLess(time.perf_counter() - begun, 5)
        self.assertEqual(updates.state, "asking")
        self.assertTrue(self.shows(game, game.word("update.own", "0.16.0")))
        self.assertFalse([b for b in game.package.window.buttons if b.label == game.word("update")])
        go.set()
        for thread in [t for t in threading.enumerate() if t.name == "wtu updates"]:
            self.assertTrue(thread.daemon, "it does not keep the game from ending")
            thread.join(10)
        game.run(1)
        self.assertEqual(updates.state, "newer")

    def test_an_answer_that_never_comes(self) -> None:
        go = threading.Event()
        self.addCleanup(go.set)
        game, updates = self.threaded(lambda: (go.wait(20), se.releases("v9.0.0"))[1])
        game.click("update")
        game.run(25)
        self.assertEqual(updates.state, "failed")
        go.set()                                  # and when it does come after all, it belongs to a question of long ago
        for thread in [t for t in threading.enumerate() if t.name == "wtu updates"]:
            thread.join(10)
        game.run(2)
        self.assertEqual(updates.state, "failed")

    def test_closed_or_taken_out_meanwhile(self) -> None:
        go = threading.Event()
        self.addCleanup(go.set)
        game, updates = self.threaded(lambda: (go.wait(20), se.releases("v0.17.0"))[1])
        game.click("update")
        game.tap("Escape")
        go.set()
        for thread in [t for t in threading.enumerate() if t.name == "wtu updates"]:
            thread.join(10)
        game.run(2)
        game.press("F2")
        game.run(1)
        self.assertEqual(updates.state, "newer")
        game.package.take_out()
        game.run(15)


if __name__ == "__main__":
    if "--really" in sys.argv:
        with tempfile.TemporaryDirectory(prefix="wtu_") as folder:
            session = se.Session(Path(folder))
            begun = time.perf_counter()
            print(session.part("updates").newest(session.real_updates["fetch"]()), f"{time.perf_counter() - begun:.2f} s")
    else:
        unittest.main()
