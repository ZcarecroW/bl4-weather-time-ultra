"""Is there a newer version? Asked only when the player presses the button, never by itself.

The only place of the mod that uses the network, and the only one that opens anything outside of the game. What it does, and what not:
- one question to one fixed address of GitHub, over https with the certificates of Windows, without following it anywhere else. GitHub sees
  what every web page sees, the address of the connection, and the name of this mod; nothing about the player or the game is sent;
- of the answer only the number of the version is taken, three small whole numbers. Nothing is downloaded, kept or run;
- the question runs beside the game in a thread of its own, which touches nothing of the game. ``look`` takes the answer over on the
  game thread. It waits a few seconds at most: an answer that never ends is nobody's problem but that of the thread, which ends with the game.
"""

from __future__ import annotations

import json
import os
import re
import threading
from collections.abc import Callable

from .helpers import NAME, attempt, failed

HOST, PATH = "api.github.com", "/repos/ZcarecroW/bl4-weather-time-ultra/releases?per_page=5"      # "latest" would leave out every alpha
PAGE = "https://github.com/ZcarecroW/bl4-weather-time-ultra/releases"
SECONDS, MOST = 8.0, 1_000_000                    # for each step of the connection; bytes that are read (five releases have 60,000)
PATIENCE, AGAIN = 20.0, 60.0                      # after so many seconds there is no answer; so long an answer counts as fresh
_TAG = re.compile(r"v?([0-9]{1,4})\.([0-9]{1,4})\.([0-9]{1,4})(-alpha|-beta)?")
Version = tuple[int, int, int]


class NoAnswer(OSError):
    """Why there is none, in words of this file: they go into the log and into ``wtu``."""


def fetch() -> bytes:
    """The newest releases as GitHub describes them. Only in the thread: it waits."""
    from http.client import HTTPSConnection       # here, because the first time it takes a moment (the SDK has usually done it already)
    from ssl import create_default_context

    connection = HTTPSConnection(HOST, timeout=SECONDS, context=create_default_context())
    try:
        connection.request("GET", PATH, headers={"User-Agent": NAME, "Accept": "application/vnd.github+json"})
        answer = connection.getresponse()
        if answer.status != 200:                  # another address, too many questions, a fault of theirs
            raise NoAnswer(f"GitHub answers {int(answer.status)}")
        data = answer.read(MOST + 1)
    finally:
        connection.close()
    if len(data) > MOST:
        raise NoAnswer("the answer is too long")
    return data


def newest(data: bytes) -> tuple[Version, str]:
    """The highest number among the releases, and its name, put together anew: no text of the answer reaches the window."""
    found = []
    for release in json.loads(data):
        if isinstance(release, dict) and release.get("draft") is False and isinstance(tag := release.get("tag_name"), str) and (parts := _TAG.fullmatch(tag)):
            number = int(parts[1]), int(parts[2]), int(parts[3])
            found.append((number, ".".join(map(str, number)) + (parts[4] or "")))
    if not found:
        raise NoAnswer("no release in the answer")
    return max(found)


def number_of(version: str) -> Version:
    parts = _TAG.fullmatch(version)
    return (int(parts[1]), int(parts[2]), int(parts[3])) if parts else (0, 0, 0)


class Updates:
    def __init__(self, own: Callable[[], str]) -> None:
        self.own = own                            # the version that is running
        self.state = ""                           # "", asking, newest, newer, failed
        self.found = ""                           # the name of the newest one
        self._asked_at = 0.0
        self._turn = 0                            # an answer that comes too late belongs to an older question
        self._answer: tuple[int, Version, str, Exception | None] | None = None

    def ask(self, now: float) -> None:
        if self.state == "asking" or self.state in ("newest", "newer") and now - self._asked_at < AGAIN:
            return
        self._turn, self._asked_at, self._answer, self.state = self._turn + 1, now, None, "asking"
        if attempt("ask for updates", self._begin, otherwise=False) is False:
            self.state = "failed"

    def _begin(self) -> None:
        threading.Thread(target=self._work, args=(self._turn,), name="wtu updates", daemon=True).start()

    def _work(self, turn: int) -> None:
        """Beside the game: no object of the game, no word of the window, no log."""
        try:
            answer = (turn, *newest(fetch()), None)
        except NoAnswer as error:
            answer = (turn, (0, 0, 0), "", error)
        except Exception as error:  # noqa: BLE001 - only its kind: some of them repeat what the other side has sent
            answer = (turn, (0, 0, 0), "", NoAnswer(f"{type(error).__name__} {getattr(error, 'errno', None) or ''}".strip()))
        if turn == self._turn:
            self._answer = answer                 # one single step: the game thread sees all of it or nothing

    def look(self, now: float) -> None:
        """Called on the game thread while the window is open."""
        if self.state != "asking":
            return
        answer = self._answer
        if answer is None:
            if now - self._asked_at > PATIENCE:
                self._turn, self.state = self._turn + 1, "failed"
            return
        _turn, number, name, error = answer
        self._answer = None
        if error is not None:
            failed("ask for updates", error)
            self.state = "failed"
            return
        self.found, self.state = name, "newer" if number > number_of(self.own()) else "newest"

    @staticmethod
    def open_the_page() -> None:
        """In the player's browser. Always this one address."""
        os.startfile(PAGE)
