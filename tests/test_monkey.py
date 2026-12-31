"""Somebody presses everything, in any order, while friends come and go, maps change and cutscenes run. Whatever he did: no error, the
input is free when the window is closed, and "Everything back to normal" is what it says.   python -I tests/test_monkey.py"""

import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402
import surface  # noqa: E402

SKIES = ("ToD_World_P", "ToD_World_P", "ToD_World_P", "ToD_Cowbell_P", "ToD_Harmonica", "ToD_City", "ToD_Raid2", "ToD_Vault_Unknown")


class MonkeyTest(unittest.TestCase):
    def setUp(self) -> None:
        keep = tempfile.TemporaryDirectory(prefix="wtu_")
        self.addCleanup(keep.cleanup)
        self.tmp = Path(keep.name)

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self.assertEqual(errors, [])

    def travel(self, game: se.Session, rng: random.Random) -> None:
        """Another map: loading screen, new controller, new sky actor, the same friends."""
        game.pc.Pawn = None
        game.run(rng.uniform(0.2, 3), 0.1)
        sky = rng.choice(SKIES)
        layers = se.vanilla_layers(sky.casefold()) if sky.casefold() in game.part("catalog").SKIES else set()
        friends = len(game.guests)
        game.sky = se.Sky(layers | se.new_layers(), True, rng.random(), sky)
        game.sky.guests = [se.Sky(layers, False, game.sky.now, sky) for _ in range(friends)]
        bases = (se.GRASS, se.SNOW, se.BURN) if sky == "ToD_World_P" else ("Own_Cycle",)
        for zone in game.zones:
            standins.free(zone)
        game.zones = [se.Zone("WorldTimeOfDayActor", game.sky, bases[0])]
        game.zones += [se.Zone("TimeOfDayVolume", game.sky, base, (i * 1000.0, 400.0)) for i, base in enumerate(bases)] if len(bases) > 1 else []
        game.travel()

    def act(self, game: se.Session, rng: random.Random) -> str:
        window, d = game.package.window, game.director
        what = rng.choices(("click", "key", "window", "wait", "arrow", "drag", "hold", "friend", "walk", "cutscene", "travel", "language"),
                           (40, 8, 6, 14, 10, 4, 3, 2, 4, 1, 1, 1))[0]
        if what == "click" and window.is_open:
            keep = {game.word("remove"), game.word("remove.sure")}
            buttons = [b for b in window.buttons if b.action is not None and b.label not in keep and b.widget() is not None]
            if buttons:
                button = rng.choice(buttons)
                (game.point(button) if rng.random() < 0.9 else button.widget()).checked = True    # now and then the game says that the mouse is elsewhere
                what = f"click {window.tab}: {button.label}"
        elif what == "key":
            bind = rng.choice([b for b in game.mod.keybinds if "(hold)" not in b.identifier and "window" not in b.identifier])
            bind()
            what = bind.identifier
        elif what == "window":
            game.tap(rng.choice(("F2", "F2", "Escape", "Gamepad_FaceButton_Right")))
        elif what == "arrow":
            game.tap(rng.choice(("Up", "Down", "Left", "Right", "Enter", "Gamepad_RightShoulder", "Gamepad_LeftShoulder", "Gamepad_FaceButton_Bottom")), 0.05)
        elif what == "drag" and window.is_open and (slider := window._live["slider"]()) is not None:
            for _ in range(rng.randint(1, 8)):
                slider.value = rng.uniform(0, 24)
                game.run(0.1)
        elif what == "hold" and window.is_open:
            held = [b for b in window.buttons if b.hold and b.widget() is not None]
            if held:
                button = rng.choice(held)
                if rng.random() < 0.5:            # with the mouse, or with the key while other keys are tapped
                    button.widget().pressed = True
                    game.run(rng.uniform(0.1, 2))
                    button.widget().pressed = False
                else:
                    window._chosen = button.centre
                    game.held.add("Enter")
                    game.run(rng.uniform(0.1, 1))
                    game.tap(rng.choice(("Down", "Left", "Gamepad_RightShoulder", "Escape")), 0.05)
                    game.held.discard("Enter")
        elif what == "friend":
            if game.guests and rng.random() < 0.5:
                game.guests.pop()
                game.state.PlayerArray.pop()
            elif len(game.guests) < 3:
                game.join(file=rng.random() < 0.5)
        elif what == "walk":
            game.stand(rng.choice((0.0, 1000.0, 2000.0, 9000.0)))
        elif what == "cutscene":
            game.sky.bUseCinematicTimeOfDay = True
            game.run(rng.uniform(1, 8))
            game.sky.bUseCinematicTimeOfDay = False
        elif what == "travel":
            self.travel(game, rng)
        elif what == "language":
            game.language = rng.choice(("en", "de", "fr", "pl", "ru"))
        game.run(rng.choice((0.1, 0.3, 1.0, 1.0, 5.0, 40.0)), 0.1)
        return what

    def play(self, seed: int, steps: int, luck: int | None = None) -> None:
        rng, done = random.Random(seed), []
        game = se.Session(self.tmp, time=rng.random(), guests=rng.choice((0, 0, 1, 2)), file=rng.random() < 0.8, language=rng.choice(("en", "de", "it")))
        game.settings.stories_on.value = rng.random() < 0.5
        game.settings.quiet.value, game.settings.quiet_on.value = rng.choice((0, 1, 3)), rng.random() < 0.6
        game.settings.ask_first.value = rng.random() < 0.7
        luck = random.randrange(1_000_000) if luck is None else luck         # of the lottery and the stories: another one each time, but one that is told
        game.director.rng.seed(luck)
        game.run(1.5)
        window = game.package.window
        for _ in range(steps):
            done.append(self.act(game, rng))
            last = (seed, luck, done[-12:])
            self.assertEqual(standins.ERRORS, [], last)
            self.assertTrue(0.0 <= game.sky.now <= 1.0, last)
            game.run(0.5)
            self.assertEqual(game.director.clock.scrub, 0, last)             # nobody holds anything
            self.assertTrue(game.director.clock.drag is None or window.question is not None, last)
            if window.is_open:
                self.assertEqual((game.pc.ignored_look, game.pc.ignored_move), (1, 1), last)
            else:
                self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False), last)
        # and now everything back to normal
        while not game.director.ready:            # the last thing was a loading screen
            game.run(0.5)
        if not window.is_open:
            game.tap("F2")
            game.run(0.5)
        if window.question is not None:
            game.click("ask.no")
        game.click("tab.start")
        game.run(0.5)
        game.click("start.reset")
        game.run(game.settings.number(game.settings.fade) + 25)               # the weather takes its time to go
        for _ in range(20):                       # and a story may have been bringing a slow one: that has to arrive first
            if game.director.world.arrives_in() <= 0.0 and not game.sky.held:
                break
            game.run(10)
        game.arrive()
        last = (seed, luck, done[-12:])
        self.assertEqual(game.sky.held, set(), last)
        self.assertFalse(game.sky.bTimeOfDayPaused, last)
        for zone in game.zones:
            self.assertEqual(zone.base, zone.StartLayer, last)
        before = game.sky.now
        game.run(10)
        self.assertAlmostEqual((game.sky.now - before) % 1.0, 10 / se.DAY, delta=1e-4, msg=str(last))
        game.run(5)                               # two rounds of light, five seconds apart
        self.assertTrue(game.sky.light_is_right, (last, game.sky.light.seen, game.sky.shown))
        game.click("close")
        self.assertEqual((game.pc.ignored_look, game.pc.ignored_move, game.pc.bShowMouseCursor), (0, 0, False), last)
        game.package.take_out()
        self.assertEqual(game.sky.materials, surface.SHIPPED, last)
        game.run(20)
        self.assertEqual([file.name for file in self.tmp.rglob("*") if file.is_file()], [], last)

    @staticmethod
    def state(game: se.Session) -> dict[str, object]:
        d, s = game.director, game.settings
        return {"weather": (d.mode, d.look, s.region_looks()), "story": d.teller.story and d.teller.story.name, "hands off": d.teller.hands_off if d.teller.story else None,
                "minutes": d.minutes_left() if d.hold_until < 1e9 and d.mode == "hold" else None,
                **{name: getattr(s, name).value for name in ("clock", "skip", "lottery_on", "stories_on", "quiet_on", "tickets", "favourites", "world_logic", "minutes", "ask_first")}}

    def started_again(self, seeds: range) -> None:
        """What was going on goes on, whatever it was."""
        for seed in seeds:
            rng, done = random.Random(seed), []
            game = se.Session(self.tmp, time=rng.random())
            game.settings.stories_on.value, game.settings.minutes.value = rng.random() < 0.5, rng.choice((0, 0, 60))
            game.run(1.5)
            for _ in range(35):
                done.append(self.act(game, rng))
            game.run(2)
            with self.subTest(seed=seed, done=done[-8:]):
                if game.package.window.is_open:
                    game.package.window.close()
                game.settings.resume.value = True                            # one of the clicks may have been on that switch
                before, stood = self.state(game), game.director.clock.frozen_at if game.settings.freeze.value else None
                game.pc.Pawn = None               # the way out of the game
                game.run(1.5)
                game = se.Session(self.tmp, saved=dict(se.SAVED), time=0.1)
                game.run(1.2)
                self.assertEqual(self.state(game), before)
                self.assertEqual(stood is None, not game.settings.freeze.value)
                if stood is not None:
                    self.assertAlmostEqual(game.director.clock.frozen_at, stood, delta=1e-5)

    def test_started_again_1(self) -> None:
        self.started_again(range(300, 306))

    def test_started_again_2(self) -> None:
        self.started_again(range(306, 312))

    def test_started_again_3(self) -> None:
        self.started_again(range(312, 318))

    def test_started_again_4(self) -> None:
        self.started_again(range(318, 324))

    def many(self, seeds: range) -> None:
        for seed in seeds:
            with self.subTest(seed=seed):
                self.play(seed, 90)

    def test_monkey_1(self) -> None:
        self.many(range(0, 7))

    def test_monkey_2(self) -> None:
        self.many(range(7, 14))

    def test_monkey_3(self) -> None:
        self.many(range(14, 21))

    def test_monkey_4(self) -> None:
        self.many(range(21, 28))


if __name__ == "__main__":
    unittest.main()
