"""No setting gets in the way of another one behind the player's back (rules.py).   python -I tests/test_rules.py

- a wish that is carried out has an effect, whatever was set before;
- what gives way for it was announced, and nothing else changes;
- "no" changes nothing at all.
"""

import math
import random
import sys
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402

SETTINGS = ("freeze", "clock", "skip", "lottery_on", "stories_on", "quiet_on", "world_logic", "tickets", "loop_from", "loop_to", "loop_speed", "ask_first",
            "minutes", "day_speed", "night_speed", "carry", "resume", "fade", "language", "messages", "lottery_order", "favourites")


class RulesTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def game(self, **named: Any) -> se.Session:
        game = se.Session(self.tmp, **{"time": 0.4, **named})
        game.settings.stories_on.value = False
        game.run(2)
        return game

    @staticmethod
    def look(game: se.Session) -> dict[str, Any]:
        """Everything the player has set, and what he sees of it."""
        s, d = game.settings, game.director
        state = {name: getattr(s, name).value for name in SETTINGS} | {f"theme {theme}": option.value for theme, option in s.themes.items()}
        state["stories off"] = s.silent()
        state |= {"weather": (d.mode, d.look, *s.region_looks().items()), "story": d.teller.story.name if d.teller.story else ""}
        state["stands at"] = round(d.clock.frozen_at or 0.0, 3) if s.freeze.value else None
        return state

    def shake(self, game: se.Session, rng: random.Random) -> None:
        """Any state a player can get into."""
        s, d = game.settings, game.director
        looks = list(game.part("catalog").LOOKS)
        s.world_logic.value, s.stories_on.value, s.minutes.value = rng.random() < 0.6, rng.random() < 0.6, rng.choice((0, 0, 30))
        s.tickets.value = rng.choice(({}, {"rain": 3, "clear": 1}, dict(game.part("presets").MIXES["winter"])))
        for option in s.themes.values():
            option.value = rng.random() < 0.6
        s.quiet_on.value = rng.random() < 0.6
        everything = list(game.part("story_book").BOOK)
        s.silence(rng.sample(everything, rng.choice((0, 0, 40, len(everything)))))
        steps = [lambda: d.choose(rng.choice(looks), rng.choice(("", "", "snow", "desert"))), lambda: d.freeze(rng.random() < 0.6),
                 lambda: d.set_clock(rng.choice(("game", "speed", "real", "loop"))), lambda: d.set_skip(rng.choice(("none", "night", "day"))),
                 lambda: s.put(s.lottery_on, rng.random() < 0.6 and (s.quiet_on.value or not s.stories_on.value)), lambda: d.tell(rng.choice(list(game.part("story_book").BOOK))), d.let_go]
        for step in rng.sample(steps, rng.randint(1, 5)):
            game.do(step, 0.4)
        game.run(1)

    def wishes(self, game: se.Session, rng: random.Random) -> list[tuple[str, Any, set[str], Callable[[], bool]]]:
        """Name, question, the settings that belong to the wish itself, and how one sees that it worked (some seconds later)."""
        d, s, rules = game.director, game.settings, game.director.rules
        catalog, daytime, presets = game.part("catalog"), game.part("daytime"), game.part("presets")
        look = rng.choice(list(catalog.LOOKS))
        climate = rng.choice(("", "", "snow"))
        story = rng.choice(list(game.part("story_book").BOOK))
        hour, mode = rng.choice(list(daytime.MOMENTS.values())), rng.choice(("game", "speed", "real", "loop"))
        part, loop, theme = rng.choice(("none", "night", "day")), rng.choice(list(presets.LOOPS)), rng.choice(list(s.themes))
        mix = rng.choice([name for name in presets.MIXES if name != "nothing"])

        def weather_there() -> bool:
            wanted = d._wanted(game.part("keeper").Region(catalog.WORLD, se.SNOW if climate else se.GRASS, ""))
            special = catalog.LOOKS[look].base
            return d.mode == "hold" and not d.teller.telling and (climate == "" or bool(special) or s.region_looks()[climate] == look) and wanted is not None

        def near(wanted: float) -> bool:
            return abs((d.hour - wanted + 12) % 24 - 12) < 0.6

        def skipped() -> bool:
            night = daytime.is_night(d.world.time)
            return part == "none" or night == (part == "day")

        return [
            (f"weather {look} {climate}", rules.weather(look, climate), {"weather"}, weather_there),
            (f"time {hour}", rules.time(hour), {"stands at"}, lambda: near(hour)),
            (f"clock {mode}", rules.clock(mode), {"clock"}, lambda: d.clock.mode == mode),
            (f"loop {loop}", rules.loop(loop), {"clock", "loop_from", "loop_to", "loop_speed"},
             lambda: d.clock.mode == "loop" and daytime.in_loop(d.hour, *presets.LOOPS[loop][:2])),
            (f"skip {part}", rules.skip(part), {"skip"}, skipped),
            (f"story {story}", rules.story(story), {"story"}, lambda: d.teller.telling or story in d.teller.recent),
            ("stories on", rules.stories(True), {"stories_on"}, lambda: d.teller.telling or d.hold_until < math.inf or d.mode == "free"),
            ("lottery on", rules.lottery(True), {"lottery_on"}, lambda: bool(d.lottery.current) or d.teller.telling),
            ("draw", rules.draw(), {"lottery_on", "weather"}, lambda: d.ruling == d.lottery.current != ""),
            (f"mix {mix}", rules.mix(mix), {"tickets"}, lambda: presets.mix_of(s.ticket_counts()) == mix),
            (f"theme off {theme}", rules.theme(theme, False), {f"theme {theme}"}, lambda: not s.told_stories(theme)),
            (f"story of its own {story}", rules.single(story, True), {"stories off"}, lambda: story in s.told_stories()),
            ("game decides", rules.free(), {"weather"}, lambda: d.ruling == ""),
            ("no quiet stretches", rules.quiet(False), {"quiet_on"}, lambda: not s.quiet_on.value and not (s.stories_on.value and s.lottery_on.value)),
        ]

    def test_a_wish_works_and_nothing_else_gives_way_in_silence_1(self) -> None:
        self.try_wishes(range(0, 9))

    def test_a_wish_works_and_nothing_else_gives_way_in_silence_2(self) -> None:
        self.try_wishes(range(9, 18))

    def test_a_wish_works_and_nothing_else_gives_way_in_silence_3(self) -> None:
        self.try_wishes(range(18, 27))

    def test_a_wish_works_and_nothing_else_gives_way_in_silence_4(self) -> None:
        self.try_wishes(range(27, 36))

    def try_wishes(self, seeds: range) -> None:
        for seed in seeds:
            for place in range(14):
                rng = random.Random(seed * 100 + place)
                game = self.game()
                self.shake(game, rng)
                name, question, own, works = self.wishes(game, rng)[place]
                before = self.look(game)
                with self.subTest(seed=seed, wish=name, before=before):
                    self.assertTrue(all(change.text for change in question.changes))
                    game.director.wish(question)
                    after = self.look(game)
                    changed = {key for key in after if after[key] != before[key]} - own
                    if before["stands at"] is not None and after["stands at"] is None:
                        changed.discard("stands at")                          # belongs to "freeze"
                    self.assertLessEqual(bool(changed), bool(question.changes), changed)
                    self.assertLessEqual(len({key.split()[0] for key in changed}), len(question.changes), (changed, [c.text for c in question.changes]))
                    game.run(4)
                    self.assertTrue(works(), self.look(game))

    def test_no_means_no(self) -> None:
        for seed in range(12):
            rng = random.Random(seed)
            game = self.game()
            self.shake(game, rng)
            window = game.package.window
            game.press("F2")
            game.run(0.5)
            before = self.look(game)
            for name, question, _own, _works in self.wishes(game, rng):
                if not question.changes:
                    continue
                for way in ("click", "Escape"):
                    window.ask(question)
                    window._draw(game.pc)
                    self.assertIs(window.question, question)
                    game.run(0.3)
                    game.click("ask.no") if way == "click" else game.tap("Escape")
                    self.assertIsNone(window.question)
                    self.assertTrue(window.is_open, "Escape takes back the question, not the window")
                    now = self.look(game)
                    self.assertEqual({key: value for key, value in now.items() if key not in ("story", "weather")},
                                     {key: value for key, value in before.items() if key not in ("story", "weather")}, name)

    # --- one by one: what is asked, and the three answers
    def asked(self, game: se.Session, label: str) -> list[str]:
        game.click(label)
        question = game.package.window.question
        return [change.text for change in question.changes] if question is not None else []

    def test_the_night_comes_although_it_was_left_out(self) -> None:
        game = self.game()
        game.director.set_skip("night")
        game.press("F2")
        game.click("tab.time")
        self.assertEqual(self.asked(game, "moment.night"), [game.word("change.skip_off", game.word("skip.night"))])
        self.assertTrue(any(game.word("change.skip_off", game.word("skip.night")) in i.text.replace("\n", " ") for i in se.drawn(game)), "one can read it")
        self.assertLess(game.director.hour, 13)
        game.click("ask.yes")
        game.run(2)
        self.assertEqual(game.settings.skip_part(), "none")
        self.assertAlmostEqual(game.director.hour, 22, delta=0.2)

    def test_world_logic_offers_a_third_way(self) -> None:
        game = self.game()
        game.press("F2")
        game.click("tab.weather")
        self.assertEqual(len(self.asked(game, "look.heavy_snow")), 1)
        game.click(game.word("other.logic", game.word("look.heavy_rain")) if game.package.window.question.other else "")
        game.run(1)
        self.assertTrue(game.settings.world_logic.value)
        self.assertEqual(game.sky.weather[se.GRASS], "G_Rain_Heavy")
        game.click("look.heavy_snow")
        game.click("ask.yes")
        game.run(1)
        self.assertFalse(game.settings.world_logic.value)
        self.assertEqual(game.sky.weather[se.GRASS], "Global_Snow")

    def test_a_story_that_moves_the_sun(self) -> None:
        game = self.game()
        game.director.freeze(True)
        stood = game.sky.now
        game.press("F2")
        game.click("tab.stories")
        game.click("theme.madness")
        self.assertEqual(self.asked(game, "story.rewind_day"), [game.word("change.unfreeze", game.director.stands_at())])
        game.click("other.story")
        game.run(20)
        self.assertEqual(game.director.teller.story.name, "rewind_day")
        self.assertAlmostEqual(game.sky.now, stood, delta=0.001)
        game.click("story.disco")
        game.click("ask.yes")
        game.run(20)
        self.assertFalse(game.settings.freeze.value)
        self.assertNotAlmostEqual(game.sky.now, stood, delta=0.02)

    def test_dont_ask_again(self) -> None:
        game = self.game()
        game.settings.lottery_on.value = True
        game.run(1)
        game.press("F2")
        game.click("tab.weather")
        self.assertEqual(self.asked(game, "look.rain"), [game.word("change.lottery_off")])
        game.click("ask.always")
        self.assertEqual((game.settings.ask_first.value, game.settings.lottery_on.value, game.director.look), (False, False, "rain"))
        game.settings.lottery_on.value = True
        game.run(1)
        game.click("look.foggy")
        self.assertIsNone(game.package.window.question)
        self.assertFalse(game.settings.lottery_on.value)
        self.assertIn(game.word("change.lottery_off"), game.package.window._said, "but it is said")

    def test_keys_say_what_gave_way(self) -> None:
        game = self.game()
        game.settings.lottery_on.value = True
        game.run(1)
        game.press("Favourite 2")
        game.run(1)
        text = " ".join(i.text.replace("\n", " ") for i in se.drawn(game))
        self.assertIn(game.word("look.heavy_rain"), text)
        self.assertIn(game.word("change.lottery_off"), text)

    def test_pulling_the_sun_out_of_a_loop(self) -> None:
        game = self.game()
        game.director.set_loop(18.5, 20.0, 0.5)
        game.run(3)
        game.press("F2")
        game.run(0.5)
        game.package.window._live["slider"]().value = 9.0
        game.run(0.3)
        question = game.package.window.question
        self.assertEqual([c.text for c in question.changes], [game.word("change.clock_game", game.word("clock.loop"))])
        self.assertTrue(18 < game.director.hour < 20.5, "the sun waits for the answer")
        game.click("ask.yes")
        game.run(2)
        self.assertAlmostEqual(game.director.hour, 9, delta=0.2)
        self.assertEqual(game.settings.clock_mode(), "game")

    def test_what_waits_is_shown_with_a_way_out(self) -> None:
        game = self.game()
        s, d = game.settings, game.director
        s.stories_on.value = True
        game.do(lambda: d.choose("rain"))
        d.freeze(True)
        d.set_clock("speed")
        game.press("F2")
        game.click("tab.stories")
        self.assertEqual(len(d.rules.waits("stories")), 2)
        game.click("wait.let_go")
        self.assertEqual(d.mode, "free")
        game.click("tab.time")
        self.assertEqual(len(d.rules.waits("time")), 1)
        game.click("wait.run")
        self.assertFalse(s.freeze.value)
        self.assertEqual([d.rules.waits(tab) for tab in ("stories", "lottery", "time")], [[], [], []])

    def test_values_that_would_not_go_together_are_not_offered(self) -> None:
        game = self.game()
        s = game.settings
        s.lottery_from.value, s.lottery_to.value = 15, 15
        s.loop_from.value, s.loop_to.value = 18.0, 18.5
        s.clock.value = "Loop between two times"
        game.press("F2")
        window = game.package.window
        rng = random.Random(4)
        for tab in ("lottery", "time"):
            game.click("tab." + tab)
            for _ in range(60):
                button = rng.choice([b for b in window.buttons if b.label in ("+", "-") and b.action is not None])
                window._do(game.pc, button.action, game._now)
                self.assertLessEqual(s.number(s.lottery_from), s.number(s.lottery_to))
                self.assertNotEqual(s.number(s.loop_from) % 24, s.number(s.loop_to) % 24)

    def test_who_decides(self) -> None:
        """The start page names the one who really decides."""
        for seed in range(20):
            rng = random.Random(seed)
            game = self.game()
            self.shake(game, rng)
            game.run(2)
            d = game.director
            game.arrive()
            who = d.who_weather()[d.deciding()][0]
            self.assertEqual(who == "who.game", d.ruling == "" and d.mode != "hold", (seed, who, d.ruling))
            before = game.sky.now
            game.run(3)
            moved = abs(game.sky.now - before)
            if d.who_time()[d.deciding_time()][0] == "who.freeze":
                self.assertLess(moved, 0.001)


if __name__ == "__main__":
    unittest.main()
