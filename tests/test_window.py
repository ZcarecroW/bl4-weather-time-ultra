"""The window: every page in every language, clicks, keys, and that the game gets its input back.   python -I tests/test_window.py"""

import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

PAGES = ("start", "weather", "stories", "lottery", "time", "settings")
LANGUAGES = ("en", "fr", "it", "de", "es-ES", "es-419", "pt-BR", "pl", "ru", "ja", "ko", "zh-Hans", "zh-Hant", "th")      # as the game calls them


class WindowTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def tearDown(self) -> None:
        self.assertEqual(standins.ERRORS, [])

    def open(self, page: str = "", **named) -> se.Session:
        game = se.Session(self.tmp, **named)
        game.settings.stories_on.value = False
        game.run(1.5)
        game.press("F2")
        game.run(0.5)
        self.assertTrue(game.package.window.is_open)
        if page:
            game.click("tab." + page)
            game.run(0.5)
        return game

    def input_is_back(self, game: se.Session) -> None:
        self.assertFalse(game.package.window.is_open)
        self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False))

    # --- how it looks
    def everything_fits(self, game: se.Session, why: object) -> None:
        pages, letters = game.part("pages"), game.part("letters")
        items = se.drawn(game)
        for item in items:
            if item.text:
                self.assertNotIn(letters.BREAK, item.text)
                self.assertGreaterEqual(round(item.font * 4 / 3, 1), 10, (why, item.text))
                lines = item.text.split("\n")
                for line in lines:
                    self.assertLessEqual(letters.width(line) * item.font * 4 / 3, item.w + 1, (why, line))
                self.assertLessEqual(item.y + len(lines) * item.font * 4 / 3 * 1.2, pages.Y + pages.HEIGHT, (why, item.text))
        page = [i for i in items if i.level == 200 and i.cls == "TextBlock"]
        for n, a in enumerate(page):               # no text runs into the one below it
            for b in page[n + 1:]:
                high = [t.text.count("\n") * t.font * 4 / 3 * 1.2 + t.font * 4 / 3 for t in (a, b)]
                apart = a.x + a.w <= b.x + 1 or b.x + b.w <= a.x + 1 or a.y + high[0] <= b.y + 1 or b.y + high[1] <= a.y + 1
                self.assertTrue(apart, (why, a.text, b.text))
        inside = [i for i in items if i.cls in ("Button", "CheckBox") and i.w < 1900]
        for n, a in enumerate(inside):
            self.assertTrue(pages.X <= a.x and a.x + a.w <= pages.X + pages.WIDTH and a.y + a.h <= pages.BOTTOM + 1, (why, a))
            for b in inside[n + 1:]:
                if a.level != b.level and 900 in (a.level, b.level):
                    continue                      # a question lies above everything
                apart = a.x + a.w <= b.x + 0.01 or b.x + b.w <= a.x + 0.01 or a.y + a.h <= b.y + 0.01 or b.y + b.h <= a.y + 0.01
                self.assertTrue(apart, (why, a, b))

    def every_page(self, language: str) -> None:
        game = self.open(language=language, guests=2)
        window, d, catalog = game.package.window, game.director, game.part("catalog")
        self.assertEqual(d.t.language, game.part("words").tongue(language))
        d.choose("thunder_fury")
        d.freeze(True)
        game.settings.stories_on.value = game.settings.lottery_on.value = True
        views = [("start", {}), ("settings", {})]
        views += [("weather", {"group": group}) for group in catalog.GROUPS] + [("lottery", {"tickets_of": group}) for group in ("mixes", *catalog.GROUPS)]
        views += [("stories", {"theme": theme}) for theme in ("nature", "dread", "cosmic", "madness")]
        for page, fields in views:
            vars(window).update(tab=page, **fields)
            window._draw(game.pc)
            game.run(0.6)
            self.everything_fits(game, (language, page, fields))
            for button in window.buttons:         # and every button explains itself, in the room there is
                self.assertIsNotNone(button.about, (language, page, button.label))
                window._explain(button.about)
                title, body = window._live["help_title"], window._live["help"]
                self.assertTrue(title.seat.text and body.seat.text, (language, button.label))
                self.assertLessEqual(title.y + (title.seat.text.count("\n") + 1) * 20 * 1.32, body.y + 1, (language, title.seat.text))
                self.assertLessEqual(body.y + (body.seat.text.count("\n") + 1) * 16 * 1.32, body.y + body.h, (language, body.seat.text))
        window.tab = "settings"                   # and every answer to "is there a newer version?"
        for state in ("asking", "newest", "newer", "failed"):
            window.updates.state, window.updates.found = state, "1000.1000.1000-alpha"
            window._draw(game.pc)
            game.run(0.6)
            self.everything_fits(game, (language, "update", state))
        window.updates.state = ""
        window.tab, book, s = "stories", game.part("story_book").BOOK, game.settings
        for theme, silent, kinds in (("nature", set(book), True), ("nature", {"summer_storm", "first_snow"}, True), ("dread", {"white_silence"}, False)):
            window.theme = theme                  # all lines that something waits, two numbers, a kind that is off
            s.silence(silent)
            for option in s.themes.values():
                option.value = kinds
            window._draw(game.pc)
            game.run(0.6)
            self.everything_fits(game, (language, "stories", theme, len(silent), kinds))
            for button in window.buttons:
                window._explain(button.about)
                body = window._live["help"]
                self.assertLessEqual(body.y + (body.seat.text.count("\n") + 1) * 16 * 1.32, body.y + body.h, (language, button.label, body.seat.text))
            for question in (d.rules.single("white_silence", True), d.rules.stories(True)):
                window.question = question
                window._draw(game.pc)
                game.run(0.4)
                self.everything_fits(game, (language, question.title, theme))
                window.question = None
        s.silence(())
        window.tab = "time"
        for mode in ("game", "speed", "loop", "real"):
            d.set_clock(mode)
            window._draw(game.pc)
            game.run(0.4)
            self.everything_fits(game, (language, "time", mode))
        questions = [d.rules.story("rewind_day"), d.rules.weather("frozen_desert", "snow"), d.rules.weather("heavy_snow"), d.rules.skip("night")]
        d.tell("summer_storm")
        d.set_skip("day")
        for question in (*questions, d.rules.weather("red_night", "desert"), d.rules.draw(), d.rules.free()):
            window.question = question
            window._draw(game.pc)
            game.run(0.4)
            self.everything_fits(game, (language, question.title))
            window.question = None

    def test_every_page_in_every_language_1(self) -> None:
        for language in LANGUAGES[:4]:
            with self.subTest(language=language):
                self.every_page(language)

    def test_every_page_in_every_language_2(self) -> None:
        for language in LANGUAGES[4:8]:
            with self.subTest(language=language):
                self.every_page(language)

    def test_every_page_in_every_language_3(self) -> None:
        for language in LANGUAGES[8:11]:
            with self.subTest(language=language):
                self.every_page(language)

    def test_every_page_in_every_language_4(self) -> None:
        for language in LANGUAGES[11:]:
            with self.subTest(language=language):
                self.every_page(language)

    def test_without_the_weather_file(self) -> None:
        game = self.open("weather", file=False)
        window = game.package.window
        window.group = "sky"
        window._draw(game.pc)
        game.run(0.5)
        self.everything_fits(game, "no file")
        aurora = next(b for b in window.buttons if b.label == game.word("look.aurora"))
        closest = game.part("catalog").look_of(game.part("likeness").LIKENESS["aurora"].split()[0].partition("@")[0])
        self.assertIn(game.word("here.file", game.word(f"look.{closest}")), aurora.about()[1])

    def test_it_explains_what_is_below_the_mouse(self) -> None:
        game = self.open("weather")
        window = game.package.window

        def column() -> tuple[str, str]:
            return window._live["help_title"]().Text, " ".join(window._live["help"]().Text.split())

        self.assertEqual(column()[0], game.word("tab.weather"))
        button = next(b for b in window.buttons if b.label == game.word("look.heavy_snow"))
        game.point(button)
        game.run(0.3)
        title, body = column()
        self.assertEqual(title, game.word("look.heavy_snow"))
        for part in (game.word("look.heavy_snow.about"), game.word("seen.all"), game.word("here.logic", game.word("look.heavy_rain")),
                     game.word("help.changes"), game.word("change.logic_off", game.word("look.heavy_snow"), game.word("look.heavy_rain"))):
            self.assertIn(part, body)
        button.widget().hovered = False
        game.run(0.3)
        self.assertEqual(column()[0], game.word("tab.weather"))
        game.tap("Down")                          # arrow keys and controller get the same words
        game.tap("Down")
        self.assertNotEqual(column()[0], game.word("tab.weather"))

    def looks_like_new(self, game: se.Session, why: object) -> None:
        """Closes the window, opens a new one and compares every widget on the screen."""
        window = game.package.window

        def look() -> list[tuple]:
            window._said = ""
            window._refresh()
            window._light(None, game._now)
            window._explain(None)
            return sorted((i.cls, i.z, round(i.x, 2), round(i.y, 2), i.w, i.h, i.text, i.face, i.font if i.text else 0,
                           tuple(round(v, 4) for v in vars(i.tint).values()) if i.tint is not None else ()) for i in se.drawn(game)
                          if i.z != 106)                  # the marker follows the sun

        stayed = look()
        question = window.question
        window.close()
        window.open(game.pc, game._now)
        window.question = question
        window._draw(game.pc)
        while window.overlay.busy:
            window.overlay.work()
        self.assertEqual(stayed, look(), why)

    def test_a_window_that_stayed_looks_like_a_new_one(self) -> None:
        """The widgets are used again and again and only told what changed: after any number of clicks nothing old may be left over."""
        for seed in range(8):
            with self.subTest(seed=seed):
                rng = random.Random(seed)
                game = self.open(guests=1, time=0.4)
                window = game.package.window
                game.click("freeze")
                for _ in range(30):
                    button = rng.choice([b for b in window.buttons if b.action is not None and b.label != game.word("close")])
                    window._do(game.pc, button.action, game._now)
                    if not window.is_open:        # the mod was removed, by two clicks
                        break
                if window.is_open:
                    game.run(3)
                    self.looks_like_new(game, seed)

    def test_buttons_that_go_and_come_back(self) -> None:
        """Without tickets there is nothing to take away: these buttons go, and come back with a mix."""
        game = self.open("lottery", time=0.4)
        window = game.package.window
        game.click("group.film")

        def takers() -> int:
            return sum(b.label == "-" and b.action is not None and b.box.w < 30 for b in window.buttons)

        self.assertEqual(takers(), 1)             # the everyday mix has golden hour
        for mix, count in (("everything", 25), ("nothing", 0), ("everything", 25), ("nothing", 0), ("everyday", 1)):
            game.click("lottery.mixes")
            game.click("mix." + mix)
            if window.question is not None:
                game.click("ask.yes")
            game.click("group.film")
            self.assertEqual(takers(), count, mix)
            self.looks_like_new(game, mix)

    def test_tiles_follow_what_happens_without_a_click(self) -> None:
        game = self.open("weather")
        window = game.package.window
        window.group = "sky"

        def lit() -> set[str]:
            return {b.label for b in window.buttons if b.fill == game.part("window").AMBER}

        self.assertNotIn(game.word("look.aurora"), lit())
        game.director.choose("aurora")            # as a story or a key would do it
        game.run(0.5)
        self.assertIn(game.word("look.aurora"), lit())

    # --- what a click does
    def test_weather_by_click(self) -> None:
        game = self.open("weather", guests=1)
        game.click("look.heavy_rain")
        game.run(1)
        self.assertEqual(game.guests[0].weather[se.GRASS], "G_Rain_Heavy")
        self.assertIn(game.word("look.heavy_rain"), game.package.window._live["status"]().Text)
        self.assertEqual([w for w in game.widgets if w.in_view], [game.package.window.overlay.root], "no second message behind the window")
        game.click("region.desert")
        game.click("look.heavy_dust")
        game.run(1)
        self.assertEqual((game.sky.weather[se.GRASS], game.sky.weather[se.BURN]), ("G_Rain_Heavy", "S_Dust_Heavy"))
        game.click("free")
        self.assertIsNotNone(game.package.window.question, "the weather of the region would be forgotten")
        game.click("ask.yes")
        game.run(3)
        self.assertEqual(set(game.sky.weather.values()), {""})

    def test_the_start_page(self) -> None:
        game = self.open(time=0.4, guests=1)
        d = game.director
        game.click("start.night")
        game.run(1)
        self.assertAlmostEqual(d.hour, 22, delta=0.2)
        game.click("start.day")
        game.run(1)
        self.assertAlmostEqual(d.hour, 8, delta=0.2)
        game.click("start.surprise")
        game.run(1)
        self.assertTrue(d.look and d.mode == "hold")
        chosen = d.look
        keeps = [b for b in game.package.window.buttons if b.label == game.word("fav.keep")]
        game.point(keeps[2]).checked = True
        game.run(0.3)
        self.assertEqual(game.settings.favourite(2), chosen)
        game.click("start.story")
        game.run(0.5)
        self.assertTrue(d.teller.telling)
        game.click("loop.sunset")
        if game.package.window.question is not None:
            game.click("ask.yes")
        self.assertEqual(game.settings.clock_mode(), "loop")
        game.click("freeze")
        game.click("start.reset")
        game.run(80)                              # some skies need a neutral one in between, and that waits for the one that is arriving
        self.assertEqual((d.mode, d.teller.telling, game.settings.freeze.value, game.settings.stories_on.value), ("free", False, False, False))
        self.assertEqual(game.sky.held, set())
        self.assertEqual(game.settings.favourite(2), chosen, "what was collected stays")
        game.run(45)                              # until the game's own weather has come softly the mod leads the clock
        self.assertFalse(game.sky.bTimeOfDayPaused)

    def test_time_by_click(self) -> None:
        game = self.open("time", guests=1)
        game.click("freeze")
        self.assertTrue(game.settings.freeze.value)
        game.click("frozen")
        self.assertFalse(game.settings.freeze.value)
        before = game.director.hour
        rewind = game.point(next(b for b in game.package.window.buttons if b.hold == -1))
        rewind.pressed = True
        game.run(2)
        rewind.pressed = False
        game.run(1)
        self.assertAlmostEqual(before - game.director.hour, 3, delta=0.5)
        game.click("moment.midnight")
        game.run(1)
        self.assertAlmostEqual((game.director.hour + 12) % 24, 12, delta=0.1)
        game.click("clock.speed")
        self.assertEqual(game.settings.clock.value, "Own speed")
        game.click("loop.sunset")
        game.run(3)
        self.assertEqual((game.settings.clock_mode(), game.settings.loop_from.value), ("loop", 18.5))
        self.assertTrue(18.4 < game.director.hour < 20.1)

    def test_stories_lottery_settings_by_click(self) -> None:
        game = self.open("stories")
        window = game.package.window
        game.click("theme.madness")
        game.click("story.gold_rush")
        self.assertEqual(game.director.teller.story.name, "gold_rush")
        game.click("stories.end")
        self.assertFalse(game.director.teller.telling)
        game.click("tab.lottery")
        game.click("mix.nothing")
        self.assertEqual(game.settings.ticket_counts(), {})
        game.click("group.vanilla")
        plus = [b for b in window.buttons if b.label == "+"][2]
        game.point(plus).checked = True
        game.run(0.25)
        self.assertEqual(game.settings.ticket_counts(), {"clear": 1})
        game.click("tab.settings")
        game.click("Deutsch")
        game.click("tab.weather")
        game.click("Verrückte Farben")
        self.assertTrue(any(b.label == "Goldregen" for b in window.buttons))
        self.assertEqual(se.SAVED["Language"], "Deutsch")
        game.click("tab.settings")
        game.click("Wie das Spiel (English)")
        self.assertEqual(game.director.t.language, "en")

    def test_it_speaks_like_the_game(self) -> None:
        """Without any setting, and again when the player has changed the language of the game."""
        game = self.open(language="de-DE")
        self.assertEqual(game.package.window.buttons[0].label, "Zeit anhalten")
        self.assertIn("Meldungen", game.settings.messages.display_name)
        self.assertEqual(game.settings.messages.identifier, "Messages", "the settings file does not change with the language")
        game.click("close")
        game.language = "xx"
        game.press("F2")
        game.run(0.5)
        self.assertEqual(game.package.window.buttons[0].label, "Freeze time")

    def test_how_long_a_weather_stays_counts_at_once(self) -> None:
        game = self.open()
        game.do(lambda: game.director.choose("rain"))
        game.do(lambda: game.director.keep_for(10))
        self.assertEqual(game.director.minutes_left(), 10)
        game.run(605, frame=0.5)
        self.assertEqual(game.director.mode, "free")

    # --- input
    def test_input_goes_back(self) -> None:
        for way in ("button", "F2", "Escape", "Gamepad_FaceButton_Right", "idle", "disable"):
            with self.subTest(way=way):
                game = self.open()
                self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (1, 1, True))
                if way == "button":
                    game.click("close")
                elif way == "idle":
                    game.run(302, frame=0.5)
                elif way == "disable":
                    game.mod.disable()
                else:
                    game.tap(way)
                self.input_is_back(game)
                self.assertEqual(game.contexts, ["AddMappingContext", "RemoveMappingContext"])

    def test_closes_only_after_the_key_was_let_go(self) -> None:
        """Else the game sees the same Escape and opens its pause menu."""
        for key in ("Escape", "F2"):
            game = self.open()
            game.run(0.2)
            game.held.add(key)
            game.run(1.0)
            self.assertTrue(game.package.window.is_open)
            self.assertEqual(game.contexts, ["AddMappingContext"])
            game.held.clear()
            game.run(0.2)
            self.input_is_back(game)
            game.run(1.0)
            self.assertFalse(game.package.window.is_open, "and it stays closed")

    def test_the_key_that_opened_it_may_still_be_down(self) -> None:
        game = se.Session(self.tmp)
        game.run(1.5)
        game.held.add("F2")
        game.press("F2")
        game.run(1.0)
        self.assertTrue(game.package.window.is_open)
        game.held.clear()
        game.run(1.0)
        self.assertTrue(game.package.window.is_open)

    def test_opens_even_when_the_keybinds_of_the_sdk_are_dead(self) -> None:
        game = se.Session(self.tmp)
        game.run(1.5)
        game.tap("F2")
        self.assertTrue(game.package.window.is_open)
        game.run(0.5)
        game.tap("F2")
        self.input_is_back(game)
        game.pc.bShowMouseCursor = True           # a menu of the game is open
        game.tap("F2")
        self.assertFalse(game.package.window.is_open)

    def test_a_refusing_game_does_not_trap_the_player(self) -> None:
        """One step of closing fails: everything else is given back all the same."""
        game = self.open()

        def refuse(*_args) -> None:
            raise RuntimeError("no")

        game.package.window._block = refuse
        game.click("close")
        self.input_is_back(game)
        self.assertIn("free the keys", game.part("helpers").problems)
        self.assertEqual(len(standins.ERRORS), 1)
        standins.ERRORS.clear()

    def test_drag_the_sun(self) -> None:
        for frozen in (False, True):
            with self.subTest(frozen=frozen):
                game = self.open(guests=1, time=0.4)
                game.do(lambda: game.director.choose("rain"), 3)
                if frozen:
                    game.click("freeze")
                draws = game.sky.draws
                for step in range(40):
                    game.package.window._live["slider"]().value = 12 + step * 0.2
                    game.run(0.05)
                game.run(0.15)
                self.assertAlmostEqual(game.director.hour, 19.8, delta=0.1)
                self.assertAlmostEqual(game.guests[0].now, game.sky.now, delta=0.01)
                game.run(4)
                hour = game.director.hour
                game.run(60)
                self.assertEqual(game.sky.draws, draws, "pulling the sun draws no new weather")
                self.assertEqual(game.sky.bTimeOfDayPaused, frozen)
                self.assertAlmostEqual(game.director.hour - hour, 0 if frozen else 0.17, delta=0.08)

    def test_controller_and_arrow_keys(self) -> None:
        game = self.open("weather", guests=1)
        window = game.package.window
        for key in ("Gamepad_DPad_Right", "Right", "Gamepad_DPad_Down", "Down", "Down", "Down"):
            game.tap(key)
        chosen = window._at_choice()
        self.assertIn(chosen.label, {game.director.name(look) for look in game.part("catalog").LOOKS})
        game.tap("Gamepad_FaceButton_Bottom")
        if window.question is not None:           # "yes" is where the choice begins
            game.run(0.7)
            game.tap("Gamepad_FaceButton_Bottom")
        game.run(1)
        self.assertIsNone(window.question)
        self.assertEqual(game.director.name(game.director.look), chosen.label)
        game.tap("Gamepad_RightShoulder")
        self.assertEqual(window.tab, "stories")
        for _ in range(3):
            game.tap("Gamepad_LeftShoulder")
        self.assertEqual(window.tab, "settings")

    def test_every_button_can_be_reached_with_the_arrow_keys(self) -> None:
        game = self.open(guests=1)
        window = game.package.window
        for tab, fields in (("start", {}), ("weather", {}), ("weather", {"group": "combo"}), ("stories", {}), ("lottery", {}), ("lottery", {"tickets_of": "sky"}),
                            ("time", {}), ("settings", {})):
            vars(window).update(tab=tab, **fields)
            window._draw(game.pc)
            window._chosen = None
            window._move(0, 1, 0.0)
            seen, waiting = set(), [window._at_choice().centre]
            while waiting:
                place = waiting.pop()
                if place in seen:
                    continue
                seen.add(place)
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    window._chosen = place
                    window._move(dx, dy, 0.0)
                    waiting.append(window._chosen)
            missing = [b.label for b in window.buttons if b.centre not in seen]
            self.assertEqual(missing, [], tab)

    def test_the_game_keeps_the_keyboard(self) -> None:
        """A widget with the focus would swallow the arrow keys and the D-pad: also after clicks, and after another program."""
        game = self.open(guests=1)
        window = game.package.window

        def moves(why: str) -> None:
            window._chosen = None
            game.tap("Down")
            first = window._chosen
            game.tap("Gamepad_DPad_Right")
            self.assertIsNotNone(first, why)
            self.assertNotEqual(first, window._chosen, why)

        moves("just opened")
        game.click("tab.stories")
        moves("after a click")
        game.pc.bShowMouseCursor = False
        game.run(0.5)
        moves("after another program")
        for widget in (w for shown in game.widgets if shown.in_view for w in (shown, *shown.all_children())):
            self.assertFalse(getattr(widget, "bIsFocusable", False))
            if str(widget.Class.Name) in ("Button", "CheckBox", "Slider"):
                self.assertIs(widget.IsFocusable, False, widget.Class.Name)

    def test_hold_with_the_controller(self) -> None:
        game = self.open(time=0.4)
        window = game.package.window
        window._chosen = next(b.centre for b in window.buttons if b.hold == 1)
        before = game.director.hour
        game.tap("Gamepad_FaceButton_Bottom", 2.0)
        self.assertGreater(game.director.hour - before, 2)
        self.assertEqual(game.director.clock.scrub, 0)

    def test_the_cursor_comes_back_after_another_program(self) -> None:
        game = self.open()
        game.pc.bShowMouseCursor = False
        game.run(0.5)
        self.assertTrue(game.pc.bShowMouseCursor)

    def test_no_stretching(self) -> None:
        for width, height in ((3440, 1440), (1920, 1200), (5120, 1440), (1280, 720)):
            standins.Library.ANSWERS["GetViewportSize"] = se.Obj(X=float(width), Y=float(height))
            try:
                game = self.open()
                pages = game.part("pages")
                scale = min(width / 1920, height / 1080)
                boxes = [i for i in se.drawn(game) if i.cls == "Border"]
                panel = max(boxes, key=lambda i: i.w)
                self.assertAlmostEqual(panel.w / panel.h, pages.WIDTH / pages.HEIGHT, places=3)
                self.assertAlmostEqual(panel.x + panel.w / 2, width / 2, places=1)
                self.assertAlmostEqual(panel.w, pages.WIDTH * scale, places=1)
                shield = max((i for i in se.drawn(game) if i.cls == "Button"), key=lambda i: i.w)
                self.assertEqual((shield.x, shield.y, shield.w, shield.h), (0, 0, width, height))
            finally:
                standins.Library.ANSWERS["GetViewportSize"] = se.Obj(X=1920.0, Y=1080.0)

    def test_without_the_font_of_the_game(self) -> None:
        """Then the engine's own font has to do, and the window works all the same."""
        game = se.Session(self.tmp)
        canvas = game.part("canvas")

        def nothing(cls: str, path: str) -> object:
            if cls == "Font":
                raise ValueError(path)
            return real(cls, path)

        real, canvas.unrealsdk.find_object = canvas.unrealsdk.find_object, nothing
        loaded = []
        canvas.unrealsdk.load_package = loaded.append
        game.run(1.5)
        game.press("F2")
        game.run(1)
        self.assertTrue(game.package.window.is_open)
        self.assertEqual(loaded, ["/Game/Fonts/Industry"], "tried once, not with every text")

    # --- first start, report, menu
    def test_first_start_and_report(self) -> None:
        game = se.Session(self.tmp, has_settings=False)
        self.assertTrue(game.mod.by_itself, "on without a visit to the mod menu")
        self.assertFalse(se.Session(self.tmp, has_settings=True).mod.by_itself, "later the player decides")
        game = se.Session(self.tmp, has_settings=False)
        game.run(2)
        shown = [i.text for i in se.drawn(game) if i.text]
        self.assertTrue(any("F2" in text for text in shown), shown)
        self.assertTrue(game.settings.greeted.value)
        rival = standins.keybind("their key", "F2", lambda: None)
        game.other_mods = [game.mod, se.Obj(name="Other Mod", is_enabled=True, keybinds=[rival]), se.Obj(name="Off", is_enabled=False, keybinds=[rival])]
        game.lines.clear()
        game.mod.commands[0].run()
        text = "\n".join(game.lines)
        for expected in ("host", "tod_world_p", "weather file: found", "key F2 is also used by: Other Mod", "no problems", "language: en"):
            self.assertIn(expected, text)
        self.assertNotIn("Off", text.replace("Office", ""))

    def test_the_menu_of_the_sdk_holds_only_what_excludes_nothing(self) -> None:
        """There nobody can be asked. Other menus (Nexus 388) leave out lists of more than 64 choices and rows after the 100th."""
        game = se.Session(self.tmp)
        rows, waiting, seen = 0, [(option, 1) for option in game.mod.options], set()
        while waiting:
            option, level = waiting.pop()
            if option.is_hidden or type(option).__name__ == "HiddenOption":
                continue
            rows += 1
            seen.add(option.identifier)
            self.assertLessEqual(len(option.display_name), 80)
            self.assertLessEqual(len(option.description), 700)
            self.assertLessEqual(len(getattr(option, "choices", [])), 64, option.identifier)
            self.assertLessEqual(level, 4)
            waiting += [(child, level + 1) for child in getattr(option, "children", [])]
        self.assertLessEqual(rows + len(game.mod.keybinds) + 3, 100)
        self.assertEqual(seen, {"General", "Everything else", "Language", "Messages", "Ask before other settings change", "Continue after a restart",
                                "Everything back to normal", "Remove the mod", "Yes, delete everything of this mod"})

    def test_new_map_while_open(self) -> None:
        game = self.open()
        game.travel()
        game.run(1)
        self.assertFalse(game.package.window.is_open)
        self.assertEqual((game.pc.ignored_look, game.pc.bShowMouseCursor), (0, False))

    def test_not_for_guests(self) -> None:
        game = se.Session(self.tmp)
        game.sky.authority = False
        game.run(2)
        game.press("F2")
        game.run(0.2)
        self.assertFalse(game.package.window.is_open)
        self.assertTrue(any("host" in i.text for i in se.drawn(game)), "but it says why")

    def test_keys(self) -> None:
        game = se.Session(self.tmp)
        game.settings.stories_on.value = False
        game.run(1.5)
        for bind in game.mod.keybinds:
            if "(hold)" in bind.identifier:
                bind.callback(0)
                game.run(0.5)
                bind.callback(1)
            elif not bind.identifier.startswith("Open the window"):
                bind()
            game.run(1)
        self.assertEqual([b.identifier for b in game.mod.keybinds if b.key], ["Open the window"])


if __name__ == "__main__":
    unittest.main()
