"""Host and guests: does everybody see the same time and the right weather?   python -I tests/test_coop.py"""

import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402
import standins  # noqa: E402


def apart(a: float, b: float) -> float:
    """Seconds of the game's day between two fractions."""
    return abs((a - b + 0.5) % 1.0 - 0.5) * se.DAY


class Coop(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def game(self, **named) -> se.Session:
        game = se.Session(Path(self._tmp.name), **named)
        game.settings.stories_on.value = named.get("stories", False)
        game.run(1.5)
        return game

    def tearDown(self) -> None:
        self.assertEqual(standins.ERRORS, [])

    def test_one_leaves_and_another_joins(self) -> None:
        """Between two looks of the mod: the number is the same, but the new one knows nothing yet."""
        game = se.Session(Path(self._tmp.name), guests=1)
        game.settings.stories_on.value = False
        game.run(3)
        game.do(lambda: game.director.choose("silent_film"), 60)
        game.sky.guests.pop()
        game.state.PlayerArray.pop()
        friend = game.join()                      # without the file, and the list names a weather that this PC does not know
        self.assertNotIn("G_Clear", friend.weather.values())
        game.run(40, 0.1)
        self.assertEqual(friend.weather[se.GRASS], "G_Clear")
        asked = len(game.sky.log)                 # and that was that: nobody is told again and again
        game.run(60, 0.1)
        self.assertEqual(len(game.sky.log), asked)

    # --- the bug this mod exists for
    def test_the_old_way_lets_guests_run_on(self) -> None:
        """The "cinematic" hold of older mods: night for the host for ever, morning for his friends after a while."""
        host = se.Sky(se.vanilla_layers(), True, 0.85)
        guest = se.Sky(se.vanilla_layers(), False, 0.85)
        host.guests = [guest]
        host.CinematicTimeOfDay, host.bUseCinematicTimeOfDay = 0.85, True
        for _ in range(1800):
            host.tick(1.0), guest.tick(1.0), host.send()
        self.assertEqual(host.seen_time, 0.85)
        self.assertGreater(apart(guest.seen_time, 0.85), 1700)

    def test_writing_the_pause_flag_alone_does_not_reach_guests(self) -> None:
        host, guest = se.Sky(set(), True, 0.85), se.Sky(set(), False, 0.85)
        host.guests = [guest]
        host.bTimeOfDayPaused = True              # what a direct property write does: nothing is marked as changed
        host.ForceNetUpdate()
        for _ in range(600):
            host.tick(1.0), guest.tick(1.0), host.send()
        self.assertFalse(guest.bTimeOfDayPaused)
        self.assertGreater(apart(guest.now, host.now), 500)

    # --- time
    def test_frozen_time_stands_for_everybody_for_hours(self) -> None:
        game = self.game(guests=3, time=0.85)
        game.do(game.director.toggle_freeze)
        frozen = game.sky.now
        game.run(2 * 3600, frame=0.5)
        for sky in (game.sky, *game.guests):
            self.assertLess(apart(sky.seen_time, frozen), 0.5)
            self.assertTrue(sky.bTimeOfDayPaused)
        self.assertFalse(game.sky.bUseCinematicTimeOfDay)

    def test_a_friend_who_joins_later_sees_the_frozen_time(self) -> None:
        game = self.game(time=0.85)
        game.do(game.director.toggle_freeze)
        late = game.join()
        game.run(1200, frame=0.5)
        self.assertLess(apart(late.now, game.sky.now), 0.5)

    def test_time_runs_again_for_everybody(self) -> None:
        game = self.game(guests=1)
        game.do(game.director.toggle_freeze)
        game.run(30)
        game.do(game.director.toggle_freeze)
        before = game.sky.now
        game.run(300, frame=0.2)
        self.assertAlmostEqual(apart(game.sky.now, before), 300, delta=3)
        self.assertLess(apart(game.sky.now, game.guests[0].now), 1)

    def test_a_chosen_time_while_frozen(self) -> None:
        game = self.game(guests=2)
        game.do(game.director.toggle_freeze)
        for hour in (0.0, 6.0, 12.0, 21.5):
            game.do(lambda hour=hour: game.director.set_hour(hour), 4)
            want = game.part("daytime").fraction_of(hour)
            for sky in (game.sky, *game.guests):
                self.assertLess(apart(sky.now, want), 1, hour)
                self.assertTrue(sky.bTimeOfDayPaused)

    def test_a_chosen_time_while_running(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.set_hour(22.0), 10)
        want = game.part("daytime").fraction_of(22.0)
        self.assertLess(apart(game.guests[0].now, want), 13)
        self.assertLess(apart(game.guests[0].now, game.sky.now), 1)
        self.assertFalse(game.guests[0].bTimeOfDayPaused)

    def test_own_speed_reaches_guests(self) -> None:
        for speed in (0.25, 10.0, 45.0):
            with self.subTest(speed=speed):
                game = self.game(guests=1, time=0.2)
                game.settings.clock.value, game.settings.day_speed.value = "Own speed", speed
                start = game.sky.now
                game.run(60)
                self.assertAlmostEqual(apart(game.sky.now, start), 60 * speed, delta=max(2, 60 * speed * 0.02))
                self.assertLess(apart(game.guests[0].now, game.sky.now), max(1, speed * 0.4))

    def test_rewind_and_let_go(self) -> None:
        for frozen in (False, True):
            with self.subTest(frozen=frozen):
                game = self.game(guests=1, time=0.4)
                if frozen:
                    game.do(game.director.toggle_freeze)
                before = game.director.hour
                rewind = next(b for b in game.mod.keybinds if b.identifier.startswith("Rewind"))
                rewind.key = "PageDown"
                game.held.add("PageDown")
                rewind.callback(0)
                game.run(2)
                game.held.clear()
                rewind.callback(1)
                game.run(0.5)
                after = game.director.hour
                self.assertAlmostEqual(before - after, 3.0, delta=0.4)
                game.run(60)
                moved = apart(game.sky.now, game.part("daytime").fraction_of(after))
                self.assertLess(moved, 3) if frozen else self.assertAlmostEqual(moved, 60, delta=5)
                self.assertLess(apart(game.guests[0].now, game.sky.now), 1)

    def test_a_lost_key_release_does_not_race_on(self) -> None:
        game = self.game(time=0.4)
        forward = next(b for b in game.mod.keybinds if b.identifier.startswith("Fast forward"))
        forward.key = "PageUp"
        game.held.add("PageUp")
        forward.callback(0)
        game.run(1)
        before = game.director.hour
        game.held.clear()                         # let go in a menu: no event
        game.run(20)
        self.assertLess(game.director.hour - before, 0.2)

    def test_loop_and_skipped_night(self) -> None:
        game = self.game(guests=1, time=0.3)
        s = game.settings
        s.clock.value, s.loop_from.value, s.loop_to.value, s.loop_speed.value = "Loop between two times", 18.0, 21.0, 30.0
        seen = []
        for _ in range(400):
            game.run(1, frame=0.1)
            seen.append(game.director.hour)
        self.assertGreater(min(seen[2:]), 17.9)
        self.assertLess(max(seen[2:]), 21.1)
        self.assertLess(apart(game.guests[0].now, game.sky.now), 15)
        s.clock.value, s.skip.value = "The game's clock", "The night"
        game.do(lambda: game.director.set_hour(20.1), 400)
        self.assertFalse(game.part("daytime").is_night(game.sky.now))

    def test_real_clock(self) -> None:
        import time
        game = self.game(guests=1)
        game.settings.clock.value = "Real clock of this PC"
        game.run(5)
        local = time.localtime()
        self.assertLess(abs((game.director.hour - local.tm_hour - local.tm_min / 60 + 12) % 24 - 12), 0.1)
        self.assertLess(apart(game.guests[0].now, game.sky.now), 1)

    # --- weather
    def test_vanilla_weather_reaches_everybody(self) -> None:
        game = self.game(guests=2)
        game.do(lambda: game.director.choose("heavy_rain"))
        expected = {se.GRASS: "G_Rain_Heavy", se.SNOW: "M_Snow_Heavy", se.BURN: "S_Dust_Heavy"}
        for sky in (game.sky, *game.guests):
            self.assertEqual(sky.weather, expected)

    def test_new_weather_with_and_without_the_file(self) -> None:
        game = self.game(guests=1)
        with_file = game.join(file=True)
        game.run(15)
        game.do(lambda: game.director.choose("golden_rain"), 4)
        self.assertEqual(game.sky.weather[se.GRASS], "WTU_GoldenRain")
        self.assertEqual(with_file.weather[se.GRASS], "WTU_GoldenRain")
        rain, snow, *_rest = game.part("likeness").LIKENESS["golden_rain"].split()
        self.assertEqual((game.guests[0].weather[se.GRASS], game.guests[0].weather[se.SNOW]), (rain, snow))

    def test_new_weather_for_a_friend_who_joins_during_it(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("thunder_fury"), 4)
        plain, full = game.join(), game.join(file=True)
        self.assertNotIn(se.GRASS, plain.weather)
        self.assertEqual(full.weather[se.GRASS], "WTU_ThunderFury")
        game.run(20)
        self.assertEqual(plain.weather[se.GRASS], "G_Rain_Heavy")
        self.assertEqual(full.weather[se.GRASS], "WTU_ThunderFury")

    def test_weather_stays_after_jumps_of_the_clock(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("snow"))
        game.settings.world_logic.value = False
        game.run(6)
        for hour in (3.0, 14.0, 20.5):
            game.do(lambda hour=hour: game.director.set_hour(hour), 3)
            for sky in (game.sky, game.guests[0]):
                self.assertEqual(sky.weather[se.GRASS], "Global_Snow")

    def test_weather_that_the_game_replaced_comes_back(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("foggy"))
        game.sky._show(se.GRASS, "G_Clear")
        game.run(8)
        self.assertEqual(game.guests[0].weather[se.GRASS], "G_Foggy")

    def test_neutral_step_before_a_vanilla_weather(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("noir"), 4)
        game.sky.log.clear()
        game.do(lambda: game.director.choose("rain"), 40)
        grass = [layer for base, layer in game.sky.log if base == se.GRASS]
        self.assertEqual(grass, ["WTU_Neutral", "G_Rain_Medium"])

    def test_given_back(self) -> None:
        game = self.game(guests=1)
        for look in ("heavy_rain", "volcanic_ash"):
            game.do(lambda look=look: game.director.choose(look), 4)
            game.do(game.director.free, 62)
            self.assertEqual(set(game.sky.weather.values()), {""}, look)
            game.sky.log.clear()
            game.run(20)
            self.assertEqual(game.sky.log, [], "nothing is asked any more")

    def test_combination_puts_one_sky_over_the_world_and_back(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("red_night"), 4)
        self.assertEqual({zone.base for zone in game.zones}, {se.BURN})
        self.assertEqual(game.guests[0].weather[se.BURN], "Global_BLOODRAIN")
        self.assertLess(apart(game.director.world.time, game.part("daytime").fraction_of(0.0)), 30)
        game.do(game.director.free, 4)
        self.assertEqual([zone.base for zone in game.zones], [se.GRASS, se.GRASS, se.SNOW, se.BURN])

    def test_zones_that_load_while_travelling(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("frozen_desert"), 3)
        late = se.Zone("TimeOfDayVolume", game.sky, se.SNOW, (9000.0, 10.0))
        game.zones.append(late)
        game.run(2)
        self.assertEqual(late.base, se.BURN)
        game.zones.remove(late)
        game.do(game.director.free, 3)
        again = se.Zone("TimeOfDayVolume", game.sky, se.SNOW)                # dropped before, loaded again under its name and with the old order
        again.Name = game.sky.names[str(again._number)] = late.Name
        game.sky.bases[str(again._number)] = game.sky.bases[str(late._number)]
        self.assertEqual(again.base, se.BURN)
        game.zones.append(again)
        game.run(2)
        self.assertEqual(again.base, se.SNOW)

    def test_cutscene(self) -> None:
        game = self.game()
        game.do(game.director.toggle_freeze)
        game.sky.bUseCinematicTimeOfDay, game.sky.CinematicTimeOfDay = True, 0.9
        game.run(5)
        self.assertEqual((game.sky.seen_time, game.sky.disturbed), (0.9, 0))
        game.sky.bUseCinematicTimeOfDay = False
        game.run(2)
        self.assertTrue(game.sky.bTimeOfDayPaused)

    def test_one_region_only(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("clear"))
        game.do(lambda: game.director.choose("poison", "desert"))
        self.assertEqual(game.sky.weather, {se.GRASS: "G_Clear", se.SNOW: "M_Clear", se.BURN: "S_Poison"})

    def test_file_in_the_folder_but_not_loaded(self) -> None:
        """Copied while the game runs: the layer never shows, the closest vanilla weather takes its place."""
        game = self.game(guests=1)
        game.sky.layers -= {name.casefold() for name in se.new_layers()}
        game.do(lambda: game.director.choose("golden_rain"), 50)          # three tries, then seven seconds for the colours the new one could have left
        self.assertEqual(game.sky.weather[se.GRASS], game.part("likeness").LIKENESS["golden_rain"].split()[0])
        asked = len(game.sky.log)
        game.run(60)
        self.assertEqual(len(game.sky.log), asked)

    def test_dlc_maps(self) -> None:
        cases = {("ToD_Cowbell_P", "heavy_rain", True): "V_Snow_Heavy", ("ToD_Harmonica", "heavy_rain", True): "Monsoon",
                 ("ToD_Raid1_P", "rain", True): None, ("ToD_Raid1_P", "rain", False): "WTU_Rain", ("ToD_Mandolin_P", "aurora", True): "WTU_Aurora",
                 ("ToD_Cowbell_P", "golden_rain", False): "WTU_GoldenRain"}
        for (sky, look, logic), layer in cases.items():
            with self.subTest(sky=sky, look=look, logic=logic):
                game = self.game(sky=sky)
                game.settings.world_logic.value = logic
                game.do(lambda look=look: game.director.choose(look), 4)
                self.assertEqual(game.sky.weather.get("Own_Cycle"), layer)

    def test_the_prologue(self) -> None:
        game = self.game(sky="ToD_Intro_P")
        game.do(lambda: game.director.choose("heavy_rain"), 3)
        self.assertEqual(game.sky.weather["Own_Cycle"], "G_Rain_Heavy")
        game.do(lambda: game.director.choose("golden_rain"), 3)              # the file has nothing for this map
        self.assertEqual(game.sky.weather["Own_Cycle"], "G_Rain_Light")

    def test_a_broken_weather_does_not_stop_the_clock(self) -> None:
        game = self.game(guests=1, time=0.85)

        def broken() -> None:
            raise RuntimeError("renamed by a patch")

        game.director.world.regions = broken
        game.do(game.director.toggle_freeze, 60)
        self.assertLess(apart(game.guests[0].now, 0.85), 5)
        self.assertTrue(game.guests[0].bTimeOfDayPaused)
        self.assertIn("weather", game.part("helpers").problems)
        self.assertEqual(len(standins.ERRORS), 1, "said once, not every second")
        standins.ERRORS.clear()

    # --- who rules
    def test_a_guest_changes_nothing(self) -> None:
        game = self.game()
        game.sky.authority = False
        game.sky.log.clear()
        game.settings.freeze.value = True
        game.do(lambda: game.director.choose("rain"), 5)
        self.assertEqual(game.sky.log, [])
        self.assertFalse(game.sky.bTimeOfDayPaused)
        self.assertIn("host", game.director.status())

    def test_switched_off_everything_goes_back(self) -> None:
        game = self.game(guests=1)
        game.do(lambda: game.director.choose("red_night"), 4)
        game.do(game.director.toggle_freeze, 2)
        game.mod.disable()
        game.run(5)
        for sky in (game.sky, *game.guests):
            self.assertFalse(sky.bTimeOfDayPaused)
        self.assertEqual({zone.base for zone in game.zones}, {se.GRASS, se.SNOW, se.BURN})
        self.assertEqual(game.sky.weather[se.BURN], "")

    def test_restart(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("aurora"))
        game.do(game.director.toggle_freeze)
        frozen = game.director.clock.frozen_at
        game.director.save()
        saved = dict(se.SAVED)
        again = se.Session(Path(self._tmp.name), saved=saved, time=0.1)
        again.run(5)
        self.assertEqual(again.sky.weather[se.GRASS], "WTU_Aurora")
        again.arrive()
        self.assertLess(apart(again.sky.now, frozen), 1)
        fresh = se.Session(Path(self._tmp.name), saved={**saved, "Continue after a restart": False}, time=0.1)
        fresh.run(5)
        self.assertEqual(fresh.sky.log, [])
        self.assertFalse(fresh.sky.bTimeOfDayPaused)

    def test_the_day_goes_on_after_a_restart_and_on_the_next_map(self) -> None:
        """The game begins the part of the day anew each time: whoever plays for less than an hour would never see a night."""
        begin = 400 / se.DAY
        game = self.game(time=begin)
        game.run(500)
        game.pc.bShowMouseCursor = True           # the way out leads through a menu
        game.run(3)
        stood = game.sky.now
        self.assertGreater(apart(stood, begin), 450)
        game = self.game(time=begin, saved=dict(se.SAVED), guests=1)
        self.assertLess(apart(game.sky.now, stood), 5)
        self.assertLess(apart(game.guests[0].now, game.sky.now), 1)
        self.assertTrue(game.sky.bTimeOfDayPaused, "after the jump it rests, for the friend's light")
        game.run(3)
        self.assertFalse(game.sky.bTimeOfDayPaused)
        # the next map, on the same evening
        game.run(60)
        stood = game.sky.now
        game.pc.Pawn = None
        game.run(3)
        saved = dict(se.SAVED)["state"]["time"]
        self.assertLess(apart(saved, stood), 5, "on the way out it is written at once")
        sky = se.Sky(se.vanilla_layers(), True, begin)
        game.travel()
        game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS)]
        game.run(3)
        self.assertLess(apart(sky.now, stood), 8)
        game.run(3)
        self.assertFalse(sky.bTimeOfDayPaused)

    def test_the_day_goes_on_only_where_that_disturbs_nothing(self) -> None:
        begin, night = 400 / se.DAY, 6000 / se.DAY
        for name, saved, start, wanted in (
                ("the story has set another part of the day", {"state": {"time": 0.5}}, night, night),
                ("switched off", {"state": {"time": 0.5}, "The day goes on": False}, begin, begin),
                ("frozen time stands where it was frozen", {"state": {"time": 0.5, "frozen": 0.2}, "Freeze time": True}, begin, 0.2),
                ("damaged", {"state": {"time": "noon"}}, 0.5, 0.5)):
            with self.subTest(name):
                game = self.game(time=start, saved=saved)
                self.assertLess(apart(game.sky.now, wanted), 5)

    def test_a_clock_the_game_itself_has_stopped_stays_stopped(self) -> None:
        game = self.game()
        game.sky.pause(True)
        game.run(5)
        stood = game.sky.now
        game.do(game.director.toggle_freeze)
        game.do(game.director.toggle_freeze)
        game.mod.disable()
        self.assertTrue(game.sky.bTimeOfDayPaused, "that was not ours to start")
        self.assertLess(apart(game.sky.now, stood), 1)

    def test_the_clock_alone_seldom_writes_the_file(self) -> None:
        game = self.game()
        writes, before = 0, game.settings_path.stat().st_mtime_ns
        for _ in range(600):
            game.run(1)
            if (now := game.settings_path.stat().st_mtime_ns) != before:
                writes, before = writes + 1, now
        self.assertLessEqual(writes, 2, "ten minutes without a pause or a menu")
        game.run(70)
        before = game.settings_path.stat().st_mtime_ns
        game.pc.bShowMouseCursor = True           # a menu: nobody sees a frame that takes longer
        game.run(3)
        self.assertGreater(game.settings_path.stat().st_mtime_ns, before)

    def test_playlist(self) -> None:
        game = self.game(saved={"Weather lottery": True, "Lottery as a playlist": True, "Lottery: at least (minutes)": 1,
                                "Lottery: at most (minutes)": 1, "lottery_tickets": {"rain": 1, "clear": 2, "foggy": 1}})
        seen: list[tuple[str, int]] = []
        for second in range(300):
            game.run(1)
            now = game.director.lottery.current
            if not seen or seen[-1][0] != now:
                seen.append((now, second))
        self.assertEqual([name for name, _ in seen][:4], ["rain", "clear", "foggy", "rain"])
        self.assertAlmostEqual((seen[2][1] - seen[1][1]) / (seen[3][1] - seen[2][1]), 2, delta=0.2)

    def test_damaged_settings(self) -> None:
        for state in ("x", [1], {"look": 5, "left": "a", "frozen": math.nan, "story": {"story": "summer_storm", "beat": "?"}}, {"story": 3}):
            with self.subTest(state=state):
                game = se.Session(Path(self._tmp.name), saved={"state": state, "lottery_tickets": {"clear": "9", "?": 3, "foggy": math.inf},
                                                               "favourites": [1, None], "regions": {"grass": "nope", "x": "fog"}, "Freeze time": True})
                game.run(3)
                self.assertEqual(game.settings.ticket_counts(), {})
                self.assertEqual(game.settings.favourite(0), "clear")

    # --- stories and lottery
    def test_every_story_in_every_region(self) -> None:
        game = self.game(guests=1)
        for name in game.part("story_book").BOOK:
            for place in (0.0, 1000.0, 2000.0):
                game.stand(place)
                game.do(lambda name=name: game.director.tell(name), 1)
                game.run(4)
                self.assertTrue(game.director.teller.telling, name)
                self.assertTrue(game.sky.weather.get(game.zones[0].base), name)
        game.do(game.director.end_story, 160)
        self.assertEqual(game.sky.held, set())
        self.assertEqual({zone.base for zone in game.zones}, {se.GRASS, se.SNOW, se.BURN})
        self.assertFalse(game.sky.bTimeOfDayPaused)

    def test_stories_begin_by_themselves_and_leave_a_frozen_clock_alone(self) -> None:
        game = self.game(guests=1, time=0.4)
        game.settings.stories_on.value, game.settings.quiet.value = True, 1
        game.do(game.director.toggle_freeze)
        frozen, told = game.director.clock.frozen_at, set()                   # the sky is a moment ahead: a quiet sky is just arriving
        for _ in range(600):
            game.run(10, frame=0.5)
            if game.director.teller.story is not None:
                told.add(game.director.teller.story.name)
            self.assertLess(apart(game.sky.now - game.director.world._lead, frozen), 1)
            self.assertLess(apart(game.sky.now, frozen), 125, "it leans forward while a weather arrives, and comes back; and once 77 s for the light of a friend")
        self.assertGreater(len(told), 3)

    def test_no_combination_stays_behind(self) -> None:
        """Its base sky goes, and the weather in the lists of all regions goes with it."""
        game = self.game(guests=1)
        combos = [look.name for look in game.part("catalog").LOOKS.values() if look.base]
        self.assertEqual(len(combos), 60)
        for i, look in enumerate(combos):
            game.do(lambda look=look: game.director.choose(look), 2)
            self.assertTrue(game.sky.weather[game.zones[0].base], look)
            if i % 3 == 0:                        # from one to the next, and back to the game
                game.do(lambda: game.director.choose("aurora"), 2)
            if i % 2 == 0:
                game.do(game.director.free, 45)
                self.assertEqual(game.sky.held, set(), look)
                self.assertEqual({zone.base for zone in game.zones}, {se.GRASS, se.SNOW, se.BURN})

    def test_the_players_choice_ends_a_story(self) -> None:
        game = self.game()
        game.do(lambda: game.director.tell("the_long_night"), 2)
        game.do(lambda: game.director.choose("clear"), 150)                 # some skies of this story need a neutral one in between
        self.assertFalse(game.director.teller.telling)
        self.assertEqual(game.sky.weather[se.GRASS], "G_Clear")

    def test_lottery(self) -> None:
        game = self.game(guests=1)
        s = game.settings
        s.tickets.value, s.lottery_from.value, s.lottery_to.value = {"rain": 5, "foggy": 5}, 1, 2
        s.lottery_on.value = True
        seen = []
        for _ in range(60):
            game.run(20, frame=0.5)
            if not seen or seen[-1] != game.guests[0].weather[se.GRASS]:
                seen.append(game.guests[0].weather[se.GRASS])
        self.assertEqual(set(seen), {"G_Rain_Medium", "G_Foggy"})
        self.assertGreater(len(seen), 6)

    def test_new_map(self) -> None:
        game = self.game()
        game.do(lambda: game.director.choose("foggy"))
        game.do(game.director.toggle_freeze)
        frozen = game.director.clock.frozen_at
        game.pc.Pawn = None
        game.run(3)
        sky = se.Sky(se.vanilla_layers() | se.new_layers(), True, 0.1)
        game.travel()
        game.sky, game.zones = sky, [se.Zone("WorldTimeOfDayActor", sky, se.GRASS)]
        game.run(4)
        self.assertEqual(sky.weather[se.GRASS], "G_Foggy")
        game.arrive()
        self.assertLess(apart(sky.now, frozen), 1)
        self.assertTrue(sky.bTimeOfDayPaused)

    def test_little_traffic(self) -> None:
        game = self.game(guests=3)
        game.do(lambda: game.director.choose("aurora"), 30)
        before = game.sky.updates
        game.run(300, frame=0.2)
        self.assertEqual(game.sky.updates, before, "a running clock and a quiet sky send nothing")
        game.do(game.director.toggle_freeze, 5)
        before = game.sky.updates
        game.run(60)
        self.assertLessEqual(game.sky.updates - before, 6 * 60)

    def test_weather_fades_for_everybody_while_the_clock_stands(self) -> None:
        for mode in ("freeze", "standing speed", "loop of no length"):
            with self.subTest(mode=mode):
                game = self.game(guests=2, time=0.4)
                s = game.settings
                if mode == "freeze":
                    s.freeze.value = True
                elif mode == "standing speed":
                    s.clock.value, s.day_speed.value = "Own speed", 0.0
                else:
                    s.clock.value, s.loop_from.value, s.loop_to.value = "Loop between two times", 12.0, 12.0
                game.run(3)
                stood = game.sky.now
                for sky in (game.sky, *game.guests):
                    sky.longest_gap = 0.0
                game.do(lambda: game.director.choose("heavy_rain"), 26)
                for sky in (game.sky, *game.guests):
                    self.assertEqual(sky.picture[se.GRASS], "G_Rain_Heavy")
                    self.assertLess(sky.longest_gap, 0.35, "the fade is drawn in small steps")
                game.run(600, frame=0.1)
                self.assertLess(apart(game.sky.now, stood), 0.5, "standing means standing")

    def test_a_frozen_sun_really_stands(self) -> None:
        """The sky of a standing clock is drawn again and again, but the sun does not turn: Unreal ignores less than 0.0001 degrees, and
        the shadows in memory stay good. Alone, not even the number changes."""
        for guests in (0, 1):
            with self.subTest(guests=guests):
                game = self.game(guests=guests, time=0.4)
                game.do(game.director.toggle_freeze, 20)                     # a friend who has just come gets his light first
                seen: set[float] = set()
                drawn = []
                draw = game.sky.draw
                game.sky.draw = lambda draw=draw, sky=game.sky: (drawn.append(sky.now), draw())[1]
                for _ in range(200):
                    game.run(0.05)
                    seen.add(game.sky.TimeOfDay)
                self.assertGreater(len(drawn), 40, "five times a second")
                self.assertLess((max(seen) - min(seen)) * 360, 0.0001)
                self.assertEqual(len(seen), 2 if guests else 1)
                game.do(lambda: game.director.choose("heavy_rain"), 30)
                for sky in (game.sky, *game.guests):
                    self.assertEqual(sky.picture[se.GRASS], "G_Rain_Heavy")
                    self.assertLess(sky.longest_gap, 0.35, "the fade is drawn in small steps")


if __name__ == "__main__":
    unittest.main()
