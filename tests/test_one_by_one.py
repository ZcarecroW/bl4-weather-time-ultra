"""Every story has a switch of its own: which may begin by themselves, what happens when only few or none are on, and how the window
shows it.   python -I tests/test_one_by_one.py"""

import random
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402


class OneByOneTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, stories: bool = False, **named: Any) -> se.Session:
        game = se.Session(self.tmp, **{"time": 0.4, **named})
        game.settings.stories_on.value = stories
        game.run(2)
        return game

    def page(self, theme: str = "nature", **named: Any) -> se.Session:
        game = self.game(**named)
        game.press("F2")
        game.run(0.5)
        game.click("tab.stories")
        game.click("theme." + theme)
        game.run(1)
        return game

    @staticmethod
    def tick(game: se.Session, name: str) -> Any:
        """The small field beside a story."""
        title = game.word("story." + name)
        return next(b for b in game.package.window.buttons if b.label in (f"{title}: {game.word('on')}", f"{title}: {game.word('off')}"))

    def press(self, game: se.Session, name: str) -> None:
        game.point(self.tick(game, name)).checked = True
        game.run(0.4)

    @staticmethod
    def marks(game: se.Session) -> list[Any]:
        """The colours of the small fields on the screen."""
        seats = game.package.window.overlay.sheets["stories"]._seats["Border", 3]
        return [seat.tint for seat in seats if seat.shown and round(seat.place[2]) == 18]

    @staticmethod
    def book(game: se.Session, theme: str = "") -> set[str]:
        return {name for name, story in game.part("story_book").BOOK.items() if theme in ("", story.theme)}

    def only(self, game: se.Session, *names: str) -> None:
        game.settings.silence(self.book(game) - set(names))

    # --- what begins by itself
    def test_only_what_is_on_begins_by_itself(self) -> None:
        game = self.game(stories=True)
        wanted = {"summer_storm", "passing_shower", "cold_front", "wind_change"}
        self.only(game, *wanted)
        seen = []
        for _ in range(12):
            d = game.director
            d._story_at = 0.0
            game.run(1.5)
            self.assertTrue(d.teller.telling)
            seen.append(d.teller.story.name)
            d.drop_story()
        self.assertLessEqual(set(seen), wanted)
        self.assertGreater(len(set(seen)), 1)
        self.assertTrue(all(a != b for a, b in zip(seen, seen[1:])), "not twice in a row, as long as there is another one")

    def test_a_single_story_comes_again_and_again(self) -> None:
        """It used to be left out for having been told last, so it would have come once and never again."""
        game = self.game(stories=True)
        self.only(game, "passing_shower")
        for _ in range(3):
            game.director._story_at = 0.0
            game.run(1.5)
            self.assertEqual(game.director.teller.story.name, "passing_shower")
            game.director.drop_story()

    def test_a_story_of_the_night_waits_for_the_night_and_not_much_longer(self) -> None:
        game = self.game(stories=True, time=0.3)
        book = game.part("story_book").BOOK
        night = next(name for name, story in book.items() if story.hours is not None and not story.climates and story.fits(23.0, "grass") and not story.fits(12.0, "grass"))
        self.only(game, night)
        d = game.director
        d._story_at = 0.0
        game.run(200, 0.1)
        self.assertFalse(d.teller.telling)
        self.assertEqual(d.who_weather()[0][1], game.word("who.no_fit"))
        d.set_hour(23.0)
        game.run(75, 0.1)
        self.assertEqual(d.teller.story.name, night, "the quiet time is long over: it shall not begin anew because nothing had fitted before")

    def test_who_asks_for_a_story_gets_one_that_is_on(self) -> None:
        game = self.game(time=0.3)
        book = game.part("story_book").BOOK
        night = [name for name, story in book.items() if not story.fits(12.0, "grass")][:3]
        self.only(game, *night)
        for _ in range(6):
            self.assertIn(game.director.any_story().name, night, "even if none fits: those that are off are off for a reason")
        self.only(game)
        self.assertIsNotNone(game.director.any_story(), "with all of them off a click still tells one")

    def test_off_still_means_by_hand(self) -> None:
        game = self.page()
        self.press(game, "summer_storm")
        self.assertEqual(game.settings.stories_off.value, ["summer_storm"])
        game.click("story.summer_storm")
        game.run(1)
        self.assertEqual(game.director.teller.story.name, "summer_storm")

    # --- the window
    def test_the_small_fields(self) -> None:
        game = self.page()
        s, pages = game.settings, game.part("pages")
        self.assertIn(game.word("on"), self.tick(game, "first_snow").label)
        self.press(game, "first_snow")
        self.assertIn(game.word("off"), self.tick(game, "first_snow").label)
        self.assertEqual(s.silent(), {"first_snow"})
        self.assertIsNone(game.package.window.question, "nothing else gives way")
        kind = next(b for b in game.package.window.buttons if b.label.startswith(game.word("stories.kind")))
        many = len(self.book(game, "nature"))
        self.assertTrue(kind.label.endswith(f"{many - 1}\xa0/\xa0{many}"), kind.label)
        self.assertEqual(sorted(self.marks(game)), sorted([pages.AMBER] * (many - 1) + [pages.PANEL]))
        self.press(game, "first_snow")
        self.assertEqual(s.stories_off.value, [])
        self.assertEqual(self.marks(game), [pages.AMBER] * many)

    def test_all_and_none(self) -> None:
        game = self.page("cosmic", stories=True)
        s = game.settings
        game.click("stories.none")
        self.assertEqual(s.silent(), self.book(game, "cosmic"))
        self.assertTrue(s.themes["cosmic"].value, "the kind stays on: from here a few are picked")
        self.press(game, "slow_aurora")
        self.assertEqual(s.told_stories("cosmic"), {"slow_aurora"})
        self.assertEqual(s.told_stories("nature"), self.book(game, "nature"))
        game.click("stories.all")
        self.assertEqual(s.silent(), set())
        s.themes["cosmic"].value = False
        game.run(0.5)
        game.click("stories.all")
        self.assertTrue(s.themes["cosmic"].value)

    def test_one_story_of_a_kind_that_is_off(self) -> None:
        game = self.page("dread")
        s = game.settings
        s.silence({"white_silence"})
        s.themes["dread"].value = False
        game.run(0.5)
        self.assertIn(game.word("off"), self.tick(game, "iron_in_the_air").label, "nothing of this kind begins, and so it is shown")
        self.press(game, "iron_in_the_air")
        question = game.package.window.question
        many = len(self.book(game, "dread")) - 1
        self.assertEqual([c.text for c in question.changes], [game.word("change.kind_on", game.word("theme.dread"), many)])
        game.click("ask.no")
        self.assertEqual((s.themes["dread"].value, s.silent()), (False, {"white_silence"}))
        self.press(game, "iron_in_the_air")
        game.click("ask.yes")
        self.assertEqual(s.told_stories("dread"), self.book(game, "dread") - {"white_silence"}, "what was picked before is still picked")
        s.themes["dread"].value = False
        game.run(0.5)
        self.press(game, "white_silence")
        game.click("other.only_this")
        self.assertEqual(s.told_stories("dread"), {"white_silence"})
        self.assertEqual(s.told_stories("nature"), self.book(game, "nature"), "other kinds are none of its business")

    def test_none_is_on(self) -> None:
        game = self.page("madness", stories=True)
        s, d = game.settings, game.director
        for theme in s.themes:
            game.click("theme." + theme)
            game.click("stories.none")
        self.assertEqual(s.told_stories(), set())
        self.assertIn(game.word("wait.none_on"), [text for text, *_rest in d.rules.waits("stories")])
        d._story_at = 0.0
        game.run(3)
        self.assertFalse(d.teller.telling)
        question = d.rules.stories(True)
        self.assertEqual(len(question.changes), 1)
        found = [b for b in game.package.window.buttons if b.label == game.word("stories.all")]
        game.point(found[-1]).checked = True         # the way out in the line that says so
        game.run(0.5)
        self.assertEqual(s.told_stories(), self.book(game))
        self.assertEqual(d.rules.waits("stories"), [])

    def test_the_way_out_when_nothing_fits(self) -> None:
        game = self.page(stories=True, time=0.3)
        d, book = game.director, game.part("story_book").BOOK
        night = next(name for name, story in book.items() if not story.climates and not story.fits(12.0, "grass") and not story.moves_time)
        self.only(game, night)
        game.run(0.5)
        self.assertEqual([text for text, *_rest in d.rules.waits("stories")], [game.word("wait.no_fit")])
        found = [b for b in game.package.window.buttons if b.label == game.word("stories.now")]
        game.point(found[-1]).checked = True
        game.run(1.5)
        self.assertEqual(d.teller.story.name, night)

    def test_a_kind_or_all_stories_come_back_with_something_to_tell(self) -> None:
        game = self.game()
        s, rules = game.settings, game.director.rules
        s.silence(self.book(game, "nature"))
        question = rules.theme("nature", True)
        self.assertEqual([c.text for c in question.changes], [game.word("change.singles_on", game.word("theme.nature"))])
        question.answer()
        self.assertEqual(s.silent(), set())
        for option in s.themes.values():
            option.value = False
        s.silence(self.book(game))
        rules.stories(True).answer()
        self.assertEqual((s.told_stories(), s.stories_on.value), (self.book(game), True))

    # --- settings
    def test_rubbish_in_the_file_and_a_later_version(self) -> None:
        for rubbish in (None, 5, "summer_storm", {"summer_storm": 1}, [None, 7, ["x"], "no_such_story", "summer_storm", "summer_storm"], [["summer_storm"]] * 500):
            game = self.page(saved={"stories_off": rubbish, "Weather stories": True})
            right = {"summer_storm"} if isinstance(rubbish, list) and "summer_storm" in rubbish else set()
            self.assertEqual(game.settings.silent(), right)
            self.press(game, "first_snow")
            self.assertEqual(game.settings.stories_off.value, sorted(right | {"first_snow"}))

    def test_it_is_kept(self) -> None:
        game = self.page()
        self.press(game, "summer_storm")
        self.assertEqual(se.SAVED["stories_off"], ["summer_storm"])
        saved = dict(se.SAVED)
        again = self.game(saved=saved)
        self.assertEqual(again.settings.silent(), {"summer_storm"})
        again.do(again.director.reset)
        self.assertEqual(again.settings.silent(), {"summer_storm"}, "what the player has chosen among the stories is no weather to be reset")

    def test_random_wishes_do_what_they_say(self) -> None:
        """Nothing changes that was not announced, "no" means no, and whatever is switched on may begin."""
        for seed in range(60):
            rng = random.Random(seed)
            game = self.game() if seed % 20 == 0 else game
            s, rules, everything = game.settings, game.director.rules, sorted(self.book(game))
            for option in s.themes.values():
                option.value = rng.random() < 0.6
            s.silence(rng.sample(everything, rng.choice((0, 3, 60, len(everything)))))
            s.stories_on.value = rng.random() < 0.5
            name, theme = rng.choice(everything), rng.choice(list(s.themes))

            def state() -> dict[str, Any]:
                return {"off": s.silent(), "stories": s.stories_on.value, **{theme: option.value for theme, option in s.themes.items()}}
            on = rng.random() < 0.6
            kind = game.part("story_book").BOOK[name].theme
            for what, question, own, works in (
                ("single", rules.single(name, on), {"off"}, lambda: (name in s.told_stories()) == on),
                ("theme", rules.theme(theme, on), {theme}, lambda: bool(s.told_stories(theme)) == on),
                ("singles", rules.singles(theme, on), {"off", theme}, lambda: len(s.told_stories(theme)) == (len(self.book(game, theme)) if on else 0)),
                ("stories", rules.stories(on), {"stories"}, lambda: s.stories_on.value == on and (not on or bool(s.told_stories()))),
            ):
                before = state()
                with self.subTest(seed=seed, what=what, on=on, name=name, kind=kind):
                    question.answer()
                    after = state()
                    changed = {key for key in after if after[key] != before[key]} - own
                    self.assertLessEqual(len({key if key in ("off", "stories") else "kinds" for key in changed}), len(question.changes), changed)
                    self.assertTrue(works())
                    if what == "single":
                        self.assertLessEqual(before["off"] ^ after["off"], {name})
                break_out = rng.random() < 0.5
                if break_out:
                    break


if __name__ == "__main__":
    unittest.main()
