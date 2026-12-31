"""Snow and sand on the ground: they come and go softly, on the picture that a player sees (surface.py), and nothing of it stays behind."""

from __future__ import annotations

import math
import random
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session  # noqa: E402
import standins  # noqa: E402
import surface  # noqa: E402

PLACES = {"grass": 0.0, "snow": 1000.0, "desert": 2000.0}
STEP = 0.1
SOFT, SOFT_SPOT = 0.045, 0.12                     # so much of the ground, or of one spot, may change within a tenth of a second
WITH_THE_CLOCK = 0.1                              # and so much when another sky and another time of day come with it: then the whole picture changes


class Ground(unittest.TestCase):
    def setUp(self) -> None:
        self._folder = tempfile.TemporaryDirectory()
        standins.ERRORS.clear()

    def tearDown(self) -> None:
        errors = list(standins.ERRORS)
        standins.ERRORS.clear()
        self._folder.cleanup()
        self.assertEqual(errors, [])

    def play(self, place: str = "grass", look: str = "clear", **named: Any) -> Any:
        named["saved"] = {"Weather stories": False, "World logic": False, **named.get("saved", {})}
        game = session.Session(Path(self._folder.name), **named)
        game.run(1.0)
        game.stand(PLACES[place])
        self.choose(game, look)
        game.arrive()
        game.run(60.0, STEP)
        return game

    @staticmethod
    def choose(game: Any, look: str) -> None:
        game.do(lambda: game.director.choose(look), 0.0)

    def change(self, game: Any, look: str, seconds: float = 90.0, where: surface.Spot = surface.GROUND) -> surface.Watch:
        game.watch = surface.Watch(game, where)
        self.choose(game, look)
        game.run(seconds, STEP)
        watch, game.watch = game.watch, None
        return watch

    def test_as_the_game_does_it(self) -> None:
        """The referee knows the mistake: without the mod's help the snow of the game is there from one picture to the next, on the walls, too."""
        for look in ("snow", "heavy_dust"):
            game = self.play(saved={"Snow and sand settle on the ground (seconds)": 0}, file=False)
            for up in (surface.GROUND, surface.WALLS):
                with self.subTest(look, up=up):
                    self.assertGreater(self.change(game, look if look == "snow" else "noon_dust", 60.0, up).leap, 0.3)
                    self.change(game, "clear", 60.0)
            self.assertEqual(game.laid, 0)

    def test_snow_and_sand_settle(self) -> None:
        for look in ("snow", "whiteout", "wall_of_dust", "ember_storm", "sleet", "mud_rain", "blizzard", "noon_dust"):
            with self.subTest(look):
                game = self.play()
                watch = self.change(game, look, 120.0)
                self.assertGreater(watch.now, 0.5)
                self.assertLess(watch.leap, SOFT)
                self.assertLess(watch.spot_leap, SOFT_SPOT)
                begins = next(at for at, much in watch.curve if much > 0.05)
                done = next(at for at, much in watch.curve if much > 0.9 * watch.now)
                self.assertGreater(done - begins, 5.0 if look in ("sleet", "mud_rain") else 9.0)                 # in real rain the ground shall not stay dry

    def test_they_melt_away(self) -> None:
        for look, then in (("snow", "clear"), ("whiteout", "rain"), ("wall_of_dust", "clear"), ("ember_storm", "whiteout"), ("sleet", "clear"), ("mud_rain", "aurora"),
                           ("heavy_snow", "noon_dust")):
            with self.subTest(look, then=then):
                game = self.play(look=look)
                watch = surface.Watch(game)
                self.assertGreater(watch.look(), 0.5)
                watch = self.change(game, then, 40.0)
                self.assertLess(watch.leap, WITH_THE_CLOCK if then == "noon_dust" else SOFT)
                self.assertLess(watch.spot_leap, 2 * SOFT_SPOT if then == "noon_dust" else SOFT_SPOT)
                begins = next(at for at, much in watch.curve if much < 0.95 * watch.curve[0][1])
                gone = next(at for at, much in watch.curve if much < 0.05)
                self.assertGreater(gone - begins, 2.0)

    def test_walls_stay_free(self) -> None:
        """Half a second of snow on a wall is the ugliest part of it."""
        for look in ("snow", "whiteout", "wall_of_dust"):
            with self.subTest(look):
                self.assertLess(max(much for _at, much in self.change(self.play(), look, 60.0, surface.WALLS).curve), 0.1)

    def test_the_snow_of_the_mountains(self) -> None:
        """What belongs to a region is not hidden before more of it comes, it goes softly, and it comes back softly."""
        game = self.play("snow", "heavy_snow")
        watch = surface.Watch(game)
        self.assertGreater(before := watch.look(), 0.8)
        for look in ("noon_dust", "heavy_snow", "rain", "heavy_snow"):
            with self.subTest(look):
                watch = self.change(game, look, 90.0)
                self.assertLess(watch.leap, WITH_THE_CLOCK if look == "noon_dust" else SOFT)
        self.assertAlmostEqual(watch.now, before, 2)
        for look, then in (("clear", "heavy_snow"), ("snow", "heavy_snow")):
            game = self.play("snow", look)
            watch = self.change(game, then, 60.0)
            with self.subTest(look, then=then):
                self.assertTrue(all(new >= old - 1e-3 for (_, old), (_, new) in zip(watch.curve, watch.curve[1:], strict=False)), "it only ever becomes more")

    def test_a_walk_changes_nothing(self) -> None:
        """From one region into the other: nothing vanishes, only because another part of the map is painted in another way."""
        for look in ("clear", "heavy_snow", "whiteout"):
            game = self.play("grass", look)
            for place in ("snow", "desert", "grass", "snow", "grass"):
                with self.subTest(look, place=place):
                    game.stand(PLACES[place])
                    game.watch = watch = surface.Watch(game)
                    game.run(8.0, STEP)
                    self.assertLess(watch.leap, 1.5 * SOFT)                   # the sky of another region comes in five seconds
                    if look != "heavy_snow":      # there every region has its own kind of it, so in the desert snow is something new
                        self.assertEqual(game.sky.materials, surface.SHIPPED)
            game.watch = None

    def test_on_a_friends_pc(self) -> None:
        """The mod of a guest does nothing but this: whoever has asked for the weather, it falls on his ground."""
        game = self.play()
        game.sky.authority = False
        game.run(3.0)
        self.assertFalse(game.director.ready)
        asked = len(game.sky.log)
        game.sky.ask_from_afar = lambda layer, fade=20.0: [game.sky._show(base, layer, fade) for base in list(game.sky.weather)]
        for layer, much in (("Global_Snow", 0.5), ("G_Clear", 0.0), ("WTU_WallOfDust", 0.5), ("Global_Dust", 0.5), ("G_Rain_Light", 0.0)):
            with self.subTest(layer):
                game.watch = surface.Watch(game)
                game.sky.ask_from_afar(layer)
                game.run(90.0, STEP)
                self.assertLess(game.watch.leap, 0.13 if layer == "G_Clear" else 0.09)       # the host's change is twice as quick as ours would be
                self.assertGreaterEqual(game.watch.now, much)
        self.assertEqual(game.sky.materials, surface.SHIPPED)
        self.assertEqual(len(game.sky.log), asked)

    def test_a_friend_with_the_weather_file_alone(self) -> None:
        """Without the mod nobody helps his ground, but the new weathers are made so that snow does not come in one step."""
        def leaps() -> list[float]:
            game = self.play(guests=1, guest_file=True)
            found = []
            for look in ("whiteout", "clear", "wall_of_dust", "clear"):
                game.watch = surface.Watch(game, machine=game.guests[0])
                self.choose(game, look)
                game.run(60.0, STEP)
                found.append(game.watch.leap)
            self.assertEqual(game.guests[0].materials, surface.SHIPPED)
            return found
        for leap, most in zip(leaps(), (0.1, 0.1, 0.3, 0.3), strict=True):
            self.assertLess(leap, most)
        falls = surface.falls
        with mock.patch.object(surface, "falls", lambda layer: (tuple(max(kind, 0.0) for kind in falls(layer)[0]), *falls(layer)[1:])):
            self.assertGreater(leaps()[0], 0.4)   # as it was up to version 0.17

    def test_nothing_stays_behind(self) -> None:
        for moment in (12.0, 25.0, 40.0, 100.0):
            for way in ("off", "removed", "set to nothing"):
                with self.subTest(moment, way=way):
                    game = self.play()
                    self.choose(game, "sleet")
                    game.run(moment, STEP)
                    if moment < 60.0:
                        self.assertNotEqual(game.sky.materials, surface.SHIPPED)
                    if way == "off":
                        game.package.mod.disable()
                    elif way == "removed":
                        game.package.take_out()
                    else:
                        game.settings.settle.value = 0
                        game.run(2.5)
                    self.assertEqual(game.sky.materials, surface.SHIPPED)
                    before = game.laid
                    game.run(5.0)
                    self.assertEqual(game.laid, before)

    def test_as_soon_as_it_is_calm_everything_is_as_shipped(self) -> None:
        game = self.play()
        for look in ("snow", "wall_of_dust", "sleet", "clear", "spooky", "blood_rain", "confetti", "aurora"):
            with self.subTest(look):
                self.choose(game, look)
                game.run(150.0, 0.2)
                self.assertEqual(game.sky.materials, surface.SHIPPED)
                before = game.laid
                game.run(20.0)
                self.assertEqual(game.laid, before)

    def test_somebody_else_has_changed_it(self) -> None:
        """Another mod, or a patch of the game: hands off."""
        game = session.Session(Path(self._folder.name), saved={"Weather stories": False, "World logic": False})
        game.sky.materials["Snow Masking Controls"] = theirs = (0.66, -0.2, 1.5, 3.0)
        game.run(2.0)
        self.choose(game, "snow")
        game.run(60.0, 0.2)
        self.assertEqual((game.laid, game.sky.materials["Snow Masking Controls"]), (0, theirs))
        self.assertIn("left alone", "\n".join(game.package.report()))
        game.package.mod.disable()
        self.assertEqual((game.laid, game.sky.materials["Snow Masking Controls"]), (0, theirs))

    def test_a_new_map(self) -> None:
        """It begins with the values of the game, and what lies there lies there."""
        game = self.play()
        self.choose(game, "whiteout")
        game.run(20.0, STEP)
        self.assertNotEqual(game.sky.materials, surface.SHIPPED)
        game.zones[0] = session.Zone("WorldTimeOfDayActor", game.sky, session.GRASS)
        game.sky.materials = dict(surface.SHIPPED)
        game.travel()
        game.run(1.5)
        self.assertEqual(game.sky.materials, surface.SHIPPED)
        game.run(120.0, 0.2)
        self.assertEqual(game.sky.materials, surface.SHIPPED)

    def test_the_last_word_goes_to_the_new_map(self) -> None:
        """The mod notices a new map up to a second late. What it has written there by then is its own, and it is taken back."""
        mixed = 0
        for look in ("sleet", "whiteout"):
            for wait in (8.8, 9.0, 9.2, 12.0):
                with self.subTest(look, wait=wait):
                    game = self.play("desert")
                    self.choose(game, look)
                    game.run(wait, STEP)
                    game.sky.materials = dict(surface.SHIPPED)           # the new map, and nobody has said so
                    game.run(0.6, STEP)
                    there = [game.sky.materials[name] == value for name, value in surface.SHIPPED.items()]
                    mixed += any(there) and not all(there)
                    game.zones[0] = session.Zone("WorldTimeOfDayActor", game.sky, session.GRASS)
                    game.travel()
                    game.do(game.director.reset, 1.5)
                    self.assertTrue(game.director.world.ground_free)
                    game.run(150.0, 0.2)
                    self.assertEqual(game.sky.materials, surface.SHIPPED)
        self.assertGreater(mixed, 3)

    def test_with_every_clock(self) -> None:
        """Frozen time, a fast day and a jump: what counts is what the sky says, not when it should be there."""
        for name, wish in (("frozen", lambda d: d.freeze(True)), ("fast", lambda d: d.set_loop(8.0, 18.0, 30.0)), ("slow", lambda d: d.set_loop(8.0, 18.0, 0.2))):
            with self.subTest(name):
                game = self.play()
                game.do(lambda wish=wish, game=game: wish(game.director), 3.0)
                watch = self.change(game, "whiteout", 120.0)
                self.assertGreater(watch.now, 0.5)
                self.assertLess(watch.leap, SOFT)

    def test_a_combination_with_another_time_of_day(self) -> None:
        """Its weather comes together with the leap of the clock, forwards and backwards. Up to version 0.17 it came half a minute after a leap backwards,
        and in one step; now nobody waits, and the snow settles from then on."""
        for hour in (5.0, 21.0):
            for look, layer in (("snow_in_summer", "Global_Snow"), ("noon_dust", "Global_Dust")):
                with self.subTest(look, hour=hour):
                    game = self.play()
                    game.do(lambda game=game, hour=hour: game.director.set_hour(hour), 40.0)
                    watch = self.change(game, look, 12.0)              # up to ten of them for what was on its way before
                    self.assertGreater(game.sky._mix(game.under_foot[0]).get(layer, 0.0), 0.99)
                    self.assertLess(watch.leap, WITH_THE_CLOCK)
                    self.assertLess(watch.now, 0.4)
                    self.assertGreater(self.change(game, look, 70.0).now, 0.5)

    def test_the_snow_of_far_peaks(self) -> None:
        """The four values count for the whole picture. Up to a second reading of version 0.18 the peaks lost their snow for half a minute whenever some fell
        on the meadow where the player stood."""
        for look, then in (("whiteout", "clear"), ("stardust", "clear"), ("moonlit_snow", "aurora"), ("diamond_dust", "whiteout")):
            with self.subTest(look):
                game = self.play()
                self.assertGreater(self.change(game, look, 90.0, surface.PEAK).least, 0.9)
                self.assertGreater(self.change(game, then, 60.0, surface.PEAK).least, 0.9)

    def test_rain_keeps_the_ground_wet(self) -> None:
        """Nor does it dry in one step when snow or sand joins the rain. Alone, no kind of weather touches the shelter as long as it need not."""
        for look, then in (("hurricane", "mud_rain"), ("hurricane", "sleet"), ("mud_rain", "hurricane"), ("sleet", "thunder_fury"), ("clear", "mud_rain"), ("heavy_rain", "whiteout"),
                           ("whiteout", "heavy_rain"), ("heavy_rain", "wall_of_dust")):
            for where in (surface.GROUND, surface.WALLS):
                with self.subTest(look, then=then, up=where.up):
                    game = self.play(look=look)
                    watch = self.change(game, then, 90.0, where)
                    self.assertLess(watch.wet_leap, 0.08)
                    if then == "mud_rain" and where.up:
                        self.assertGreater(watch.wet[-1], 0.9)
        for place in ("snow", "desert"):          # there the rain is a guest itself
            for look, then in (("whiteout", "hurricane"), ("hurricane", "wall_of_dust"), ("clear", "hurricane"), ("hurricane", "clear")):
                with self.subTest(look, then=then, place=place):
                    game = self.play(place, look)
                    self.assertLess(self.change(game, then, 60.0).wet_leap, 0.12)
        # with "Sleet" the yes of the rain comes before it really pours: nothing has to be hidden for it, neither then nor later. With "Mud rain" it pours by then
        for look, then, fade, least in (("whiteout", "sleet", 5, 0.6), ("wall_of_dust", "mud_rain", None, -1.0)):
            with self.subTest(look, then=then, place="desert"):
                game = self.play("desert", look)
                if fade:
                    game.settings.fade.value = fade
                watch = self.change(game, then, 90.0)
                self.assertGreater(watch.least, least)
                self.assertLess(watch.leap, 0.2)
                self.assertGreater(watch.now, 0.9)
        game = self.play()
        for look in ("whiteout", "wall_of_dust", "stardust", "clear", "hurricane", "aurora"):
            self.choose(game, look)
            for _ in range(60):
                game.run(1.0, STEP)
                self.assertEqual(game.sky.materials["OcclusionOffset"], -500.0, look)

    def test_nobody_has_looked_in_time(self) -> None:
        """Without a body, in a long frame, or when the host's clock leaps on a friend's PC: what is there by then stays, it is not taken away again."""
        for name in ("no body", "long frame", "leap"):
            with self.subTest(name):
                game = self.play()
                if name == "leap":                # on the PC of a guest nobody announces it
                    game.sky.authority = False
                    game.run(3.0)
                    game.sky._show(game.under_foot[0], "Global_Snow", 20.0)
                    game.run(3.0, STEP)
                    game.watch = watch = surface.Watch(game)
                    game.sky.jump(0.6)
                else:
                    self.choose(game, "whiteout")
                    game.run(2.0, STEP)
                    game.watch = watch = surface.Watch(game)
                    if name == "no body":
                        game.pc.Pawn, pawn = None, game.pc.Pawn
                        game.run(25.0, STEP)
                        game.pc.Pawn = pawn
                    else:
                        game.hitch(16.0)
                highest = max((much for _at, much in watch.curve), default=0.0)
                for _ in range(100):
                    game.run(STEP, STEP)
                    self.assertGreater(watch.now, highest - 0.35)
                    highest = max(highest, watch.now)

    def test_rain_that_gets_strong_after_the_yes(self) -> None:
        """What did not have to be hidden at the moment of the yes is not hidden on the rest of the way in."""
        cover = self.play().part("cover")
        for what, last in (("wet ground", (1.0, 1.0, -0.5, -0.5, 0.6)), ("snow", (1.0, 0.66, 1.0, -0.5, 0.0))):
            with self.subTest(what):
                rule, first = cover.Cover(), (1.0, 0.0, 0.0, -0.5, 0.0)
                shelters = [rule.step(tuple(a + (b - a) * min(i, 60) / 60 for a, b in zip(first, last, strict=True)), 0, 0.1, 45.0, False).shelter
                            for i in range(120)]
                self.assertEqual(max(shelters), cover.UNTOUCHED.shelter)

    def test_nothing_is_borrowed_and_then_rain_is_expected(self) -> None:
        """In the mountains, snow that has just come back and is only half there, and the sky turns to rain: far from the no nothing has to be hidden for that."""
        cover = self.play().part("cover")
        for young in (30, 60, 120):
            with self.subTest(young):
                rule = cover.Cover()
                for i in range(41):
                    rule.step((-0.5, 0.8 - 0.0325 * i, 0.025 * i, -0.5, 0.0), cover.FLAKES, 0.1, 45.0)
                for _ in range(young):
                    before = rule.step((-0.5, -0.5, 1.0, -0.5, 0.0), cover.FLAKES, 0.1, 45.0)
                for i in range(1, 30):
                    now = rule.step((-0.5, -0.5 + 0.017 * i, 1.0 - 0.0085 * i, -0.5, 0.02 * i), cover.FLAKES, 0.1, 45.0)
                    self.assertLessEqual(now.shelter, before.shelter + 1e-6)
                    before = now

    def test_a_sky_that_all_but_stands(self) -> None:
        """Just below the yes of the rain, and it begins to pour: nobody can say from that what will be when the yes comes."""
        cover = self.play().part("cover")
        for creeps in (1e-7, 1e-5, 1e-4):
            with self.subTest(creeps):
                rule = cover.Cover()
                for i in range(300):
                    ground = rule.step((0.23, 0.2069 + creeps * i, 0.77, 0.2, 0.001 * i), cover.RAIN, 0.1, 15.0)
                    if i > 200:
                        self.assertEqual(ground, cover.UNTOUCHED)

    def test_awake_as_soon_as_something_is_asked_for(self) -> None:
        """In calm it looks twice a second. In the shortest change there is, half a second is a third of the way out."""
        for wait in (5.0, 5.1, 5.2, 5.3, 5.4):
            with self.subTest(wait):
                game = self.play("grass", "sleet")
                game.settings.fade.value = 5
                game.run(wait, STEP)
                self.assertLess(self.change(game, "mud_rain", 12.0).leap, 0.42)

    def test_it_turns_back_just_above_the_yes(self) -> None:
        """A change that has stopped halfway, a little above the yes, and then goes: from what is there, not from what the place on the way would say."""
        package = self.play()
        cover, names = package.part("cover"), package.part("game").GROUND
        for kind, other in ((cover.SAND, 0.0), (cover.FLAKES, 0.0), (cover.FLAKES, 0.8), (cover.SAND, 0.8), (cover.RAIN, 0.8)):
            for height, most in ((0.79, 0.45), (0.82, 0.3), (0.9, 0.2)):         # 0.004 a look: ten looks are left, seventeen, forty
                with self.subTest(kind=kind, other=other, height=height):
                    rule, worst, last = cover.Cover(), 0.0, None
                    for value in [*(height * i / 40 for i in range(41)), *[height] * 400, *(height - 0.004 * i for i in range(1, 60))]:
                        types = [0.0, other, 0.0, 0.0, other]
                        types[kind] = value
                        ground = rule.step(tuple(types), None, 0.1, 15.0)
                        if value == height:
                            still = ground
                        values = {name: getattr(ground, field) for field, name in names.items()}
                        spots = surface.seen((tuple(types[:4]), 0.7 * types[2], 0.7 * types[0], types[4]), None, values)
                        now = [sum(spot[i] for spot in spots) / len(spots) for i in (0, 1)]
                        if last is not None:
                            worst = max(worst, *(abs(new - old) for new, old in zip(now, last, strict=True)))
                        last = now
                    self.assertEqual(still, cover.UNTOUCHED)
                    self.assertLess(worst, most)

    def test_a_change_that_stops_on_its_way_out(self) -> None:
        """What was half gone comes back softly, and then the game has its own values again."""
        cover = self.play().part("cover")
        for home, at in ((None, 0.8), (cover.SAND, 0.4), (cover.FLAKES, 0.35)):
            for kind in (cover.SAND, cover.FLAKES):
                with self.subTest(home=home, kind=kind):
                    rule, types = cover.Cover(), [0.0, 0.0, 0.0, 0.0, 0.0]
                    for value in [*[1.0] * 300, *(1.0 - (1.0 - at) * i / 40 for i in range(41)), *[at] * 200]:
                        types[kind] = value
                        ground = rule.step(tuple(types), home, 0.1, 15.0)
                    self.assertEqual(ground, cover.UNTOUCHED)

    def test_a_change_that_ends_early(self) -> None:
        """In the mountains, after dust and rain: the snow is just coming back, and it looks as if it would go again. But the sky stops where the snow belongs."""
        cover = self.play().part("cover")
        rule, most, last = cover.Cover(), 0.0, None
        way = [(0.0, 1.0, 0.0, 0.0, 0.0)] * 5 + [(0.0, 1.0, i / 40, 0.0, 0.0) for i in range(41)] + [(i / 80, 0.5 + i / 80, 1.0 - i / 80, 0.0, 0.0) for i in range(36)]
        for types in [*way, *[(0.5, 0.5, 0.5, 0.5, 0.0)] * 100]:
            now = rule.step(types, cover.FLAKES, 0.1, 45.0, False).shelter
            if last is not None and now < last:
                most = max(most, last - now)
            last = now
        self.assertLess(most, 180.0)              # of 1500: at once it would be 500 and more
        self.assertEqual(last, cover.UNTOUCHED.shelter)

    def test_sand_that_comes_while_nobody_can_look(self) -> None:
        """It goes on from what could be seen, not from more."""
        cover = self.play().part("cover")
        for here in (0.55, 0.58, 0.6):
            with self.subTest(here):
                rule, off = cover.Cover(), (-0.5, -0.5, -0.5, 0.0)
                for i in range(41):
                    before = rule.step((here * i / 40, *off), cover.RAIN, 0.1, 45.0, False)
                after = rule.step((1.0, *off), cover.RAIN, 0.1, 45.0, False)
                self.assertLess(abs(after.sand[3] - before.sand[3]), 0.12)
                self.assertLess(abs(after.sand[1] - before.sand[1]), 0.02)

    def test_whatever_the_sky_says(self) -> None:
        """Nothing but sensible numbers ever goes to the game, and after nonsense everything comes back to its values."""
        cover, rng = self.play().part("cover"), random.Random(5)
        nonsense = (math.nan, math.inf, -math.inf, 1e30, -3.0, 7.0)
        for _ in range(200):
            rule, types, goal = cover.Cover(), [0.5] * 4 + [0.0], [0.5] * 4 + [0.0]
            for step in range(60):
                if rng.random() < 0.08:
                    goal = [rng.choice((-0.5, 0.0, 0.25, 0.5, 0.75, 1.0)) for _ in range(4)] + [rng.uniform(0.0, 1.5)]
                types = [old + (new - old) * 0.15 for old, new in zip(types, goal, strict=True)]
                said = [rng.choice(nonsense) if step < 50 and rng.random() < 0.02 else value for value in types]
                now = rule.step(tuple(said), rng.choice((None, *cover.KINDS)) if rng.random() < 0.02 else 1, rng.choice((0.0, 0.05, 0.1, 0.5)), 45.0, rng.random() < 0.02)
                self.assertTrue(-1.1 <= now.snow[1] <= -0.4 and -1.0 <= now.sand[1] <= -0.4 and 0.0 <= now.sand[3] <= 2.0, now)
                self.assertTrue(-500.0 <= now.shelter <= 1000.0 and 0.0 <= now.roofs[3] <= 1.0, now)
            for _ in range(120):
                now = rule.step((0.5, 0.5, 0.5, 0.5, 0.0), 1, 0.5, 45.0)
            self.assertEqual(now, cover.UNTOUCHED)

    def test_a_mission_sets_the_clock_meanwhile(self) -> None:
        """The sky leaps, and the mod notices it a moment later: what is there by then is not taken away again."""
        for look in ("whiteout", "wall_of_dust", "sleet"):
            for wait in (0.5, 2.0, 3.0, 5.0):
                with self.subTest(look, wait=wait):
                    game = self.play()
                    self.choose(game, look)
                    game.run(wait, STEP)
                    game.watch = watch = surface.Watch(game)
                    game.sky.jump(0.62)
                    highest = 0.0
                    for _ in range(40):
                        game.run(0.05)
                        self.assertGreater(watch.now, highest - 0.1)
                        highest = max(highest, watch.now)
                    game.watch = None
                    game.run(150.0, 0.2)
                    self.assertEqual(game.sky.materials, surface.SHIPPED)

    def test_a_weather_that_turns_back(self) -> None:
        """Snow that has not settled yet, and already the next weather: it goes from where it is, and does not vanish first."""
        for place in ("grass", "snow"):
            for look in ("whiteout", "snow", "wall_of_dust", "sleet"):
                for wait in (15.0, 25.0, 40.0):
                    with self.subTest(look, place=place, wait=wait):
                        game = self.play(place)
                        self.change(game, look, wait)
                        watch = self.change(game, "clear", 60.0)
                        self.assertLess(watch.leap, 0.09)
        for wait in (8.0, 11.0, 14.0):           # in the mountains, where the dust before had taken the snow away: it is settling again when the sky turns
            with self.subTest("after dust", wait=wait):
                game = self.play("snow", "wall_of_dust")
                game.settings.fade.value = 5
                self.change(game, "whiteout", wait)
                self.assertTrue(0.0 < game.director.cover.settled[2] < 0.38, game.director.cover.settled)
                self.assertLess(self.change(game, "clear", 60.0).leap, 0.09)

    def test_after_a_while_without_a_body_it_does_not_catch_up(self) -> None:
        game = self.play()
        self.choose(game, "wall_of_dust")
        game.run(16.0, STEP)
        game.pc.Pawn, pawn = None, game.pc.Pawn
        game.run(20.0, STEP)
        game.watch = watch = surface.Watch(game)
        game.run(1.0, STEP)
        game.pc.Pawn = pawn
        game.run(40.0, STEP)
        self.assertLess(watch.leap, 0.06)
        self.assertGreater(watch.now, 0.9)

    def test_from_the_pause_menu_to_a_friend(self) -> None:
        """Who leaves his own game out of the pause menu was "paused" for ever as a guest."""
        game = self.play()
        game.pause(3.0)
        game.pc.Pawn = None                       # the world stays paused until its map is gone
        game.pause(2.5)
        self.assertTrue(game.director.world.paused and not game.director.ready)
        game.zones[0] = session.Zone("WorldTimeOfDayActor", game.sky, session.GRASS)
        game.sky.authority = False
        game.travel(False)
        game.run(3.0)
        game.sky._show(game.under_foot[0], "Global_Snow", 20.0)
        game.watch = surface.Watch(game)
        game.run(90.0, STEP)
        self.assertGreater(game.watch.now, 0.5)
        self.assertLess(game.watch.leap, 0.09)

    def test_only_what_has_to_melt_takes_longer(self) -> None:
        def fade(first: str, then: str) -> float:
            game = self.play(look=first)
            game.sky.log.clear()
            self.choose(game, then)
            game.run(1.5)
            return max(blend.span * session.DAY for base, blend in game.sky.blends.items() if base == game.under_foot[0])
        self.assertAlmostEqual(fade("clear", "whiteout"), 20.0, 1)
        self.assertAlmostEqual(fade("snow", "whiteout"), 20.0, 1)
        self.assertAlmostEqual(fade("snow", "clear"), 40.0, 1)
        self.assertAlmostEqual(fade("whiteout", "wall_of_dust"), 40.0, 1)
        self.assertLessEqual(fade("wall_of_dust", "clear"), 21.0, "the neutral weather in between; and only that one is slower")

    def test_a_write_that_fails(self) -> None:
        """What was written before it is known, and goes back."""
        game = self.play()
        self.choose(game, "sleet")
        with mock.patch.object(session.Library, "SetScalarParameterValue", side_effect=RuntimeError("no")):
            game.run(30.0, STEP)
        self.assertNotEqual(game.sky.materials, surface.SHIPPED)
        game.package.mod.disable()
        self.assertEqual(game.sky.materials, surface.SHIPPED)
        standins.ERRORS.clear()

    def test_which_weathers_bring_what(self) -> None:
        """The table for the time to melt agrees with the recipes."""
        cover = self.play().part("cover")
        for look in self.play().part("catalog").LOOKS.values():
            if look.layer:
                kinds = surface.falls(look.layer)[0]
                self.assertEqual(cover.brings(look.layer), {kind for kind in (cover.SAND, cover.FLAKES) if kinds[kind] >= 0.75}, look.layer)

    def test_a_pause_stops_it(self) -> None:
        game = self.play()
        self.choose(game, "whiteout")
        game.run(30.0, STEP)
        before = dict(game.sky.materials)
        game.pause(20.0)
        self.assertEqual({name: value for name, value in game.sky.materials.items() if before[name] != value}.keys() - {"Snow Masking Controls"}, set())
        laid = game.laid
        game.pause(20.0)
        self.assertLessEqual(game.laid - laid, 2)


if __name__ == "__main__":
    unittest.main()
