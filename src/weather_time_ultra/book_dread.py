"""Stories of the theme "dread". Something is wrong with this sky. How a story is written: stories.py; names and first words: words/."""

from __future__ import annotations

from .stories import Beat as B
from .stories import story_of

_s = story_of("dread")

STORIES = (
    _s("something_coming", 9, {
        "hush": B("held_breath:3 calm fog", (2, 5), "creep:4 ~nothing:2", (60, 140), "slow 0.5"),
        "creep": B("fog:3 silent_ash:2", (3, 7), "flicker:3 ~nothing", (50, 100), "slow 0.3"),
        "flicker": B("dry_lightning spooky", (1, 4), "arrive:2 nothing:2", (20, 50)),
        "arrive": B("blood_rain:2 black_rain:2 !thunder_fury", (2, 6), "nothing", (6, 18)),
        "nothing": B("held_breath calm fog", (2, 5), "-", (40, 100))}),
    _s("iron_in_the_air", 8, {
        "taste": B("red_haze:2 fall1", (1, 4), "red", (40, 80)),
        "red": B("blood_rain", (4, 9), "dry:2 !moon:2", (20, 60)),
        "moon": B("blood_moon", (3, 7), "dry", (20, 50), "to 0 25"),
        "dry": B("pale_sun calm fog", (2, 4), "-", (60, 120))}),
    _s("white_silence", 6, {
        "dim": B("light_snow fog:2", (2, 5), "white", (40, 90)),
        "white": B("whiteout:2 silent_ash:2 heavy_snow", (3, 8), "thaw:3 !deeper", (30, 60)),
        "deeper": B("whiteout", (3, 6), "thaw", (20, 50), "slow 0.2"),
        "thaw": B("pale_sun:2 ink_painting", (2, 5), "-", (60, 120))}),
    _s("the_long_night", 7, {
        "stay": B("black_pearl:2 star_ocean velvet_night", (4, 9), "deeper:3 -", (40, 90), "slow 0.15"),
        "deeper": B("spooky:2 silent_ash ghost_lights blood_moon", (3, 8), "crack", (40, 90), "stop"),
        "crack": B("first_light:2 blue_hour", (2, 4), "-", (40, 90), "to 5.8 60")}, (21, 4)),
    _s("ash_after", 6, {
        "glow": B("ember_storm:2 ember_drift", (1, 4), "fall", (20, 50)),
        "fall": B("volcanic_ash:3 silent_ash:2", (4, 10), "thin", (30, 80)),
        "thin": B("silent_ash ember_drift:2", (2, 5), "-", (60, 120))}),
    _s("whispers", 6, {
        "near": B("held_breath fog:2", (2, 4), "voice", (50, 100)),
        "voice": B("spooky", (1, 3), "near2:2 silent -", (25, 60)),
        "near2": B("ghost_lights:2 silent_ash", (2, 4), "voice2 silent", (30, 70)),
        "voice2": B("spooky:2 blood_rain", (2, 4), "silent", (8, 25)),
        "silent": B("black_pearl moon_halo", (1, 3), "-", (30, 80))}, (18, 5)),
    _s("last_light", 6, {
        "fade": B("red_haze giant_sun", (1, 3), "gone", (30, 60), "to 20.1 70"),
        "gone": B("black_rain:2 ghost_lights blood_moon", (3, 7), "back:3 -", (20, 60), "slow 0.2"),
        "back": B("pale_sun calm", (2, 4), "-", (30, 70))}, (10, 18)),
    _s("red_tide", 5, {
        "tint": B("red_haze:2 ember_storm heavy_dust", (2, 5), "flood", (40, 80)),
        "flood": B("blood_rain", (3, 7), "ebb:3 !storm", (15, 40)),
        "storm": B("red_night blood_rain", (2, 4), "ebb", (10, 25)),
        "ebb": B("red_haze:2 calm", (2, 5), "-", (50, 100))}),
    _s("hollow_fog", 7, {
        "in": B("fog", (3, 6), "thick:3 out", (60, 120)),
        "thick": B("silent_ash:3 fog", (3, 8), "out:2 flash", (40, 80)),
        "flash": B("dry_lightning", (1, 2), "thick2:2 out", (6, 15)),
        "thick2": B("silent_ash", (2, 4), "out", (10, 30)),
        "out": B("pale_sun ink_painting", (2, 4), "-", (80, 160))}),
    _s("false_alarm", 5, {
        "alarm": B("dry_lightning:2 black_rain", (0.6, 1.5), "hold", (3, 8)),
        "hold": B("black_rain fog", (1, 2), "shrug:3 !again", (6, 15)),
        "again": B("thunder_fury", (0.8, 2), "shrug", (3, 8)),
        "shrug": B("golden_hour held_breath calm", (2, 4), "-", (10, 30))}),
    _s("the_watcher", 7, {
        "quiet": B("held_breath:3 haze", (2, 5), "still", (50, 110)),
        "still": B("charged_fog fog:2", (2, 6), "blink:3 ~gone", (40, 80), "slow 0.3"),
        "blink": B("spooky:2 dry_lightning", (0.6, 2), "still2:2 gone:2", (4, 12)),
        "still2": B("horror_night ghost_lights", (2, 5), "blink gone", (20, 50), "stop"),
        "gone": B("calm black_pearl", (2, 4), "-", (40, 90))}),
    _s("black_tide", 6, {
        "ink": B("ink_sky", (2, 5), "tide", (50, 100)),
        "tide": B("black_rain:3 slag_storm", (3, 8), "ebb:3 !deep", (15, 40), breathes=True),
        "deep": B("underwater ink_sky", (2, 5), "ebb", (20, 50), "slow 0.2"),
        "ebb": B("ink_painting overcast fog", (2, 5), "-", (50, 110))}),
    _s("the_wall", 6, {
        "horizon": B("copper_sky:2 light_dust", (1, 4), "wall", (40, 80)),
        "wall": B("wall_of_dust:3 black_blizzard", (3, 8), "inside:3 out", (6, 15)),
        "inside": B("black_blizzard dirty_thunder", (2, 5), "out", (15, 40)),
        "out": B("hourglass orange_world red_haze", (2, 5), "-", (40, 90))}),
    _s("no_moon_tonight", 6, {
        "dark": B("new_moon", (4, 9), "darker:3 -", (50, 110), "slow 0.4"),
        "darker": B("ink_sky horror_night:2", (3, 7), "spark:2 dawn:2", (40, 90), "stop"),
        "spark": B("dry_lightning", (0.5, 1.5), "darker2", (3, 8)),
        "darker2": B("new_moon black_pearl", (2, 5), "dawn", (20, 50)),
        "dawn": B("first_light:2 blue_hour", (2, 4), "-", (40, 90))}, (21, 3.5)),
    _s("soot_days", 6, {
        "smoke": B("pale_sun:2 copper_sky", (2, 4), "fall", (40, 80)),
        "fall": B("soot_fall:3 volcanic_ash", (4, 9), "wash:2 thin:2", (30, 70)),
        "wash": B("black_rain fall2", (2, 4), "thin", (20, 50)),
        "thin": B("pale_sun sepia", (2, 5), "-", (50, 110))}),
    _s("front_line", 5, {
        "far": B("dry_lightning:2 red_haze", (2, 4), "near", (30, 60)),
        "near": B("front_line:4", (2, 6), "lull:3 !fire", (15, 35)),
        "fire": B("rain_of_fire ember_storm", (1, 4), "lull", (5, 12)),
        "lull": B("silent_ash soot_fall fog", (2, 6), "near2 -:2", (40, 90)),
        "near2": B("front_line dirty_thunder", (1, 4), "end", (8, 20)),
        "end": B("pale_sun ember_drift", (2, 5), "-", (50, 100))}),
    _s("the_cold_comes", 6, {
        "breath": B("diamond_dust frosty_morning", (2, 4), "bite", (40, 80)),
        "bite": B("light_snow:2 snow", (2, 5), "blade:3 -", (30, 60)),
        "blade": B("ice_storm:3 whiteout", (3, 7), "glass", (10, 25)),
        "glass": B("ice_moon diamond_dust:2", (2, 6), "-", (50, 110), "slow 0.3")}),
    _s("bad_omen", 5, {
        "sun": B("hard_light giant_sun held_breath", (1, 3), "sign", (30, 60)),
        "sign": B("ring_of_fire:2 eclipse:2", (2, 5), "birds:3 !red", (15, 35), "stop"),
        "red": B("blood_rain red_giant", (2, 4), "birds", (8, 20)),
        "birds": B("ink_sky overcast", (1, 4), "past", (20, 50)),
        "past": B("pale_sun calm", (2, 5), "-", (40, 90))}, (9, 17)),
    _s("red_snowfall", 5, {
        "white": B("light_snow cloud_ceiling held_breath", (2, 4), "pink", (40, 80)),
        "pink": B("red_snow:3 snow", (3, 7), "deep:2 white2:2", (30, 70)),
        "deep": B("red_snow blood_rain:2", (2, 5), "white2", (15, 40)),
        "white2": B("snow ink_painting", (2, 5), "-", (50, 110))}),
    _s("drowned_world", 5, {
        "rain": B("cloudburst:2 fall3", (2, 5), "rise", (20, 45), breathes=True),
        "rise": B("hurricane cloudburst", (2, 5), "below:3 -", (20, 45)),
        "below": B("underwater", (3, 8), "up", (30, 60), "slow 0.2"),
        "up": B("low_mist sea_of_light lagoon", (2, 5), "-", (50, 100))}),
    _s("last_broadcast", 5, {
        "signal": B("silent_film:2 ink_painting", (1, 3), "noise", (5, 15)),
        "noise": B("charged_fog dry_lightning", (0.6, 2), "voice:3 dead", (3, 9)),
        "voice": B("noir silent_film", (2, 5), "noise2:2 dead", (5, 12)),
        "noise2": B("spark_storm spooky", (0.5, 1.5), "dead", (2, 6)),
        "dead": B("held_breath pale_sun black_pearl", (3, 6), "-", (40, 90))}),
    _s("nobody_home", 6, {
        "door": B("fog horror_night:2", (3, 6), "room", (40, 90)),
        "room": B("horror_night:2 silent_ash", (3, 7), "step:2 -", (40, 80), "slow 0.3"),
        "step": B("spooky", (0.5, 2), "room2", (4, 12)),
        "room2": B("horror_night new_moon", (2, 5), "out", (20, 50), "stop"),
        "out": B("silver_shafts calm", (2, 4), "-", (40, 90))}, (19, 5)),
    _s("breath_on_your_neck", 6, {
        "walk": B("held_breath:2 calm", (1, 3), "closer", (40, 80)),
        "closer": B("low_mist fog:2", (2, 5), "here:3 ~nothing", (40, 80)),
        "here": B("horror_night spooky", (0.8, 2.5), "turn", (5, 15)),
        "turn": B("ghost_lights charged_fog", (1, 3), "nothing:3 !here", (8, 20)),
        "nothing": B("held_breath calm", (2, 5), "-", (30, 70))}),
    _s("burning_sky", 6, {
        "orange": B("orange_world:2 red_haze", (2, 4), "catch", (40, 80)),
        "catch": B("rain_of_fire:3 ember_storm", (3, 7), "ash:3 !more", (12, 30)),
        "more": B("rain_of_fire dirty_thunder", (1, 4), "ash", (5, 12)),
        "ash": B("ember_drift:2 soot_fall", (3, 7), "-", (40, 90))}),
    _s("grave_weather", 7, {
        "earth": B("held_breath pale_sun", (2, 5), "drip", (50, 100)),
        "drip": B("fall1:3 low_mist", (4, 9), "bell:2 -", (40, 80), "slow 0.6", breathes=True),
        "bell": B("charged_fog ghost_hour spooky", (0.8, 2), "drip2", (6, 18)),
        "drip2": B("fog:2 ghost_lights", (2, 6), "-", (40, 80))}),
    _s("the_swarm", 5, {
        "hum": B("red_haze toxic_spores", (1, 3), "cloud", (30, 60)),
        "cloud": B("black_blizzard:3 soot_fall", (2, 6), "feed:2 gone:2", (8, 20)),
        "feed": B("black_blizzard toxic_spores", (2, 5), "gone", (8, 20)),
        "gone": B("copper_sky hourglass", (2, 5), "-", (15, 40))}),
    _s("poisoned_well", 6, {
        "sweet": B("lagoon toxic_spores:2", (2, 5), "sick", (40, 80)),
        "sick": B("poison:2 toxic_spores radioactive", (3, 7), "burn:2 rinse:3", (25, 60)),
        "burn": B("acid_storm", (2, 5), "rinse", (8, 20)),
        "rinse": B("fall2 fall1", (2, 5), "-", (30, 70), breathes=True)}),
    _s("countdown", 4, {
        "ten": B("held_breath:2 calm", (0.8, 2), "six", (15, 30)),
        "six": B("dry_lightning charged_fog", (0.6, 1.5), "three", (6, 15)),
        "three": B("spark_storm dirty_thunder front_line", (0.4, 1), "zero:3 ~stopped:2", (3, 8)),
        "zero": B("rain_of_fire thunder_fury !hurricane", (1, 4), "smoke", (1.5, 4)),
        "stopped": B("held_breath:2 calm", (2, 4), "-", (2, 6), "stop"),
        "smoke": B("soot_fall ember_drift", (2, 6), "-", (20, 50))}),
    _s("sleepwalker", 5, {
        "eyes": B("moon_halo:2 black_pearl", (2, 4), "drift", (40, 80), "slow 0.5"),
        "drift": B("dream_sequence:3 bubblegum_fog", (3, 6), "fall:3 wake", (40, 80), "slow 0.2"),
        "fall": B("nebula ink_sky underwater", (1.5, 4), "wake:3 !drift2", (10, 25), "fast 4"),
        "drift2": B("dream_sequence horror_night", (2, 4), "wake", (15, 40)),
        "wake": B("first_light fog", (2, 4), "-", (6, 18))}, (22, 5)),
    _s("footprints_in_ash", 6, {
        "first": B("silent_ash:3 ink_painting", (3, 6), "second", (40, 90)),
        "second": B("silent_ash soot_fall", (3, 7), "stop:2 snow:2", (30, 70), "slow 0.4"),
        "stop": B("spooky charged_fog", (0.6, 1.5), "snow", (4, 10)),
        "snow": B("light_snow ember_drift", (2, 6), "-", (50, 110))}),
)
