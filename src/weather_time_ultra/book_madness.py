"""Stories of the theme "madness". Borderlands. How a story is written: stories.py; names and first words: words/."""

from __future__ import annotations

from .stories import Beat as B
from .stories import story_of

_s = story_of("madness")

STORIES = (
    _s("four_seasons", 6, {
        "spring": B("dandelions:2 pollen", (1, 2.5), "summer", (8, 20), "to 9 15"),
        "summer": B("giant_sun golden_hour", (1, 2.5), "autumn", (8, 20), "to 15 15"),
        "autumn": B("indian_summer:2 fog", (1, 2.5), "winter", (8, 20), "to 19 15"),
        "winter": B("heavy_snow whiteout", (1.5, 3), "- !spring", (8, 20), "to 23 15")}),
    _s("gold_rush", 7, {
        "glitter": B("hourglass golden_hour", (0.8, 2), "rush:4 fools", (15, 30)),
        "fools": B("heavy_dust western", (0.8, 1.5), "rush", (8, 18)),
        "rush": B("golden_rain", (3, 6), "vault:3 broke", (8, 20)),
        "vault": B("vault_light:2 golden_glitter:3", (3, 6), "more:2 broke:2", (12, 30)),
        "more": B("honey_light giant_sun:2", (2, 4), "broke", (8, 20), "to 19 20"),
        "broke": B("black_rain:2 fall1", (1, 2.5), "-", (10, 25))}),
    _s("candy_crash", 6, {
        "sweet": B("cotton_candy:2 pastel_dream", (1, 3), "rain", (15, 40)),
        "rain": B("candy_rain:4 golden_rain", (2, 5), "crash:3 rush:2 -", (10, 25)),
        "rush": B("vaporwave candy_rain phase_storm", (1, 2), "crash:2 rain", (4, 10), "fast 20"),
        "crash": B("noir acid_storm black_rain", (1, 3), "- ~sorry", (5, 12)),
        "sorry": B("pastel_dream cotton_candy", (2, 4), "-", (20, 40))}),
    _s("toxic_party", 6, {
        "doors": B("poison fog", (1, 2), "floor", (12, 30)),
        "floor": B("acid_storm", (1, 3), "drop:2 lights:2", (6, 15)),
        "lights": B("vaporwave oil_rainbow phase_storm", (0.6, 1.5), "floor2:2 drop", (4, 9), "fast 30"),
        "floor2": B("acid_storm candy_rain", (1, 2), "drop -", (4, 9)),
        "drop": B("thunder_fury", (1, 2), "-", (3, 8))}),
    _s("mixtape", 5, {
        "one": B("candy_rain golden_rain acid_storm vaporwave", (0.7, 1.6), "two", (4, 10)),
        "two": B("noir blood_rain whiteout aurora", (0.7, 1.6), "three", (4, 10), "fast 25"),
        "three": B("golden_rain vaporwave spooky heavy_dust", (0.7, 1.6), "four:2 -", (4, 10)),
        "four": B("lava_lamp oil_rainbow candy_rain", (1, 2), "-", (6, 15), "jump 12")}),
    _s("neon_weekend", 6, {
        "sunset": B("vaporwave:3 golden_hour", (2, 5), "drive:3 rain:2 -", (15, 40), "to 19.7 30"),
        "drive": B("vaporwave:2 phase_storm aurora", (2, 5), "rain:2 dawn -:2", (10, 30), "stop"),
        "rain": B("candy_rain:2 noir", (1, 3), "drive dawn -", (6, 18)),
        "dawn": B("first_light pastel_dream", (2, 4), "-", (20, 50), "to 6.5 40")}),
    _s("sky_roulette", 4, {
        "spin": B("lava_lamp cotton_candy heavy_dust snow fog", (0.4, 0.9), "spin2", (3, 7), "fast 60"),
        "spin2": B("aurora acid_storm rain pollen", (0.4, 0.9), "spin3", (3, 7), "fast 40"),
        "spin3": B("blood_rain golden_rain spooky", (0.4, 0.9), "win", (3, 7), "fast 20"),
        "win": B("golden_rain aurora thunder_fury noir oil_rainbow", (2, 5), "-", (5, 12))}),
    _s("angry_sky", 6, {
        "grumble": B("fall2 dry_lightning", (1, 2), "rage", (8, 20)),
        "rage": B("thunder_fury acid_storm ember_storm", (1.5, 4), "sulk:2 rage2:2", (3, 8)),
        "rage2": B("whiteout heavy_dust black_rain", (1, 3), "sulk", (3, 8)),
        "sulk": B("fall1", (2, 5), "-", (30, 60), breathes=True)}),
    _s("noir_case", 6, {
        "office": B("noir", (3, 6), "twist:2 chase:3", (6, 15), "to 22 20"),
        "chase": B("neon_rain:3 thunder_fury:2", (2, 4), "roof:2 twist", (5, 14)),
        "twist": B("blood_rain golden_rain spooky", (0.6, 1.4), "roof chase", (2, 6)),
        "roof": B("black_pearl:2 silver_shafts:2", (3, 6), "closed:3 !chase", (10, 30)),
        "closed": B("noir:2 silent_film", (2, 4), "-", (5, 15))}),
    _s("rewind_day", 4, {
        "stop": B("hourglass:2 haze", (0.2, 0.5), "back", (3, 6), "stop"),
        "back": B("vaporwave noir", (0.5, 1), "again", (4, 9), "to 7 30"),
        "again": B("dandelions:2 first_light:2", (2, 4), "other:4 -", (10, 25)),
        "other": B("silent_film:2 sepia:2 underwater", (2, 4), "back2", (6, 14), "to 18 30"),
        "back2": B("oil_rainbow:2 vaporwave", (0.6, 1.2), "right", (4, 9), "to 9 25"),
        "right": B("cotton_candy:2 giant_sun:2", (3, 5), "- !other", (15, 40))}, (11, 19)),
    _s("confetti_party", 7, {
        "doors": B("golden_glitter cotton_candy", (0.8, 2), "party", (8, 20)),
        "party": B("confetti:4 candy_rain", (2, 5), "more:2 broom:2 -", (4, 12)),
        "more": B("confetti vaporwave neon_rain", (1, 3), "broom", (3, 9), "fast 15"),
        "broom": B("fall2 heavy_dust", (0.8, 2), "-", (6, 15))}),
    _s("movie_night", 7, {
        "reel": B("silent_film", (1, 3), "west crime", (3, 8)),
        "west": B("western", (1, 3), "crime:2 old", (4, 10), "to 13 12"),
        "crime": B("noir neon_rain", (1, 3), "old:2 comic", (4, 10), "to 22 12"),
        "old": B("sepia watercolour", (1, 3), "comic:2 credits", (4, 10)),
        "comic": B("hard_light", (0.8, 2), "credits", (2, 6)),
        "credits": B("ink_painting giant_sun", (1.5, 4), "-", (10, 30))}),
    _s("paint_bucket", 6, {
        "orange": B("orange_world lava_lamp", (0.7, 2), "green pink", (3, 9)),
        "green": B("emerald_rain oil_rainbow", (0.7, 2), "pink blue", (3, 9)),
        "pink": B("bubblegum_fog cherry_blossoms", (0.7, 2), "blue green2", (3, 9)),
        "green2": B("jade_moon radioactive", (0.7, 2), "wash", (3, 9)),
        "blue": B("ultraviolet turquoise_snow lagoon", (0.7, 2), "wash:3 orange", (3, 9)),
        "wash": B("fall2 cloudburst", (1, 3), "-", (6, 18))}),
    _s("weather_forecast", 7, {
        "sunny": B("giant_sun:2 forest_light", (0.8, 2), "oops:4 ~right", (10, 25)),
        "right": B("golden_hour honey_light", (2, 5), "-", (20, 50)),
        "oops": B("hurricane wall_of_dust ice_storm rain_of_fire", (1.5, 4), "sorry:3 correction", (2, 6)),
        "correction": B("calm", (0.4, 1), "oops2", (2, 5)),
        "oops2": B("thundersnow confetti slag_storm", (1, 3), "sorry", (2, 5)),
        "sorry": B("fall1 cloud_ceiling:2", (2, 5), "-", (15, 40))}),
    _s("disco", 5, {
        "lights": B("neon_rain oil_rainbow", (0.6, 1.5), "beat", (3, 8), "to 23 8"),
        "beat": B("vaporwave confetti siren_sky", (0.5, 1.2), "beat2:3 slow", (1.5, 4), "fast 60"),
        "beat2": B("phase_storm neon_rain solar_storm", (0.5, 1.2), "beat slow:2", (1.5, 4), "fast 90"),
        "slow": B("lava_lamp:2 bubblegum_fog nebula", (1, 3), "beat3 home:2", (8, 20), "slow 0.2"),
        "beat3": B("confetti ultraviolet", (0.5, 1.2), "home", (1.5, 4), "fast 60"),
        "home": B("paper_lanterns moon_halo", (2, 4), "-", (20, 40))}),
    _s("happy_hour", 6, {
        "first": B("neon_rain purple_rain", (1, 3), "second", (8, 20), "to 20.5 15"),
        "second": B("lava_lamp bubblegum_fog vaporwave", (1, 3), "third:3 home", (6, 18)),
        "third": B("dream_sequence confetti", (1, 3), "floor:3 home", (5, 15), "slow 0.3"),
        "floor": B("underwater ink_sky", (0.8, 2), "home", (3, 8), "fast 20"),
        "home": B("paper_lanterns:2 fog", (2, 4), "-", (20, 50))}),
    _s("tea_party", 6, {
        "invite": B("cherry_blossoms cotton_candy", (1, 3), "tea", (10, 25)),
        "tea": B("golden_rain mint_morning", (1, 3), "boom:3 cake", (8, 20)),
        "cake": B("candy_rain confetti", (1, 3), "boom", (4, 12)),
        "boom": B("rain_of_fire thunder_fury", (0.5, 1.5), "tea2:2 tidy", (1, 3)),
        "tea2": B("pastel_dream cherry_blossoms", (1, 3), "tidy:2 !boom", (4, 10)),
        "tidy": B("dandelions pearl_sky", (1.5, 4), "-", (10, 30))}),
    _s("psycho_weather", 6, {
        "ha": B("red_giant orange_world", (0.4, 1), "haha", (2, 6)),
        "haha": B("blood_rain slag_storm hurricane", (0.4, 1.2), "hahaha:3 sniff", (1, 4)),
        "hahaha": B("rain_of_fire solar_storm spark_storm", (0.4, 1.2), "sniff:2 haha", (1, 4)),
        "sniff": B("fall1 cherry_blossoms", (1.5, 4), "-:3 !ha", (10, 25), breathes=False)}),
    _s("clearance_sale", 6, {
        "open": B("golden_glitter:2 hourglass", (0.8, 2), "rush", (8, 20)),
        "rush": B("golden_rain confetti", (1, 3), "last:2 gone:2", (4, 12), "fast 8"),
        "last": B("vault_light golden_glitter", (0.8, 2), "gone", (4, 12)),
        "gone": B("dust pale_sun", (0.8, 2), "refund:3 -", (4, 10)),
        "refund": B("black_rain thunder_fury", (0.8, 2), "-", (2, 6))}),
    _s("upside_down", 5, {
        "day": B("giant_sun hard_light", (0.6, 1.5), "night", (3, 8), "jump 0"),
        "night": B("midnight_sun star_ocean", (0.6, 1.5), "day2:3 fix", (3, 8), "jump 12"),
        "day2": B("polar_night deep_space", (0.6, 1.5), "fix", (3, 8), "jump 23"),
        "fix": B("dream_sequence pearl_sky", (1.5, 4), "-", (10, 25), "to 9 20")}),
    _s("bad_signal", 6, {
        "picture": B("vaporwave watercolour", (0.4, 1.2), "snow", (1, 3)),
        "snow": B("silent_film charged_fog", (0.3, 1), "picture2:3 hit", (1, 3)),
        "picture2": B("neon_rain western sepia", (0.4, 1.2), "snow2:2 hit", (1, 3)),
        "snow2": B("silent_film spark_storm", (0.3, 1), "hit", (1, 3)),
        "hit": B("hard_light oil_rainbow", (0.5, 1.5), "-:2 snow", (1, 3))}),
    _s("laundry_day", 7, {
        "hang": B("dandelions watercolour giant_sun", (1, 3), "drops", (10, 30)),
        "drops": B("fall1 fall2:2", (0.5, 1.5), "hang2:3 storm", (3, 8)),
        "hang2": B("forest_light golden_hour", (0.5, 1.5), "mud:2 storm:2 drops2", (4, 12)),
        "drops2": B("cloudburst", (0.4, 1), "hang3", (2, 6)),
        "mud": B("mud_rain wall_of_dust", (0.8, 2), "hang3", (3, 8)),
        "storm": B("hurricane fall3", (0.8, 2.5), "hang3", (3, 8)),
        "hang3": B("giant_sun heat_wave", (2, 5), "-", (15, 40))}),
    _s("comic_page", 6, {
        "panel1": B("hard_light", (0.8, 2), "panel2", (2, 6)),
        "panel2": B("silent_film orange_world red_giant", (0.6, 1.5), "panel3:3 splash", (1, 4)),
        "panel3": B("ultraviolet bubblegum_fog blue_giant", (0.6, 1.5), "splash", (1, 4)),
        "splash": B("thunder_fury solar_storm rain_of_fire", (0.8, 2.5), "end", (1, 3)),
        "end": B("hard_light ink_painting", (1.5, 4), "- panel1", (4, 12))}),
    _s("slag_night", 5, {
        "ooze": B("purple_rain eridium_dust", (1, 3), "pour", (10, 25)),
        "pour": B("slag_storm", (2, 5), "spark:2 dry:2", (5, 14)),
        "spark": B("phase_storm ultraviolet spark_storm", (0.8, 2), "pour2 dry", (2, 6)),
        "pour2": B("slag_storm purple_rain", (1, 3), "dry", (4, 10)),
        "dry": B("violet_aurora amethyst", (2, 5), "-", (20, 50))}),
    _s("cold_shower", 7, {
        "sauna": B("heat_wave", (1, 3), "ice", (15, 40)),
        "ice": B("ice_storm sleet:2 whiteout", (0.6, 2), "sauna2:3 towel", (1.5, 4)),
        "sauna2": B("heat_wave copper_sky", (0.8, 2), "ice2 towel:2", (3, 9)),
        "ice2": B("thundersnow ice_storm", (0.5, 1.5), "towel", (1, 3)),
        "towel": B("pastel_dream snow_globe", (1.5, 4), "-", (15, 40))}),
    _s("five_minutes_of_everything", 5, {
        "a": B("snow confetti fog", (0.3, 0.8), "b", (2, 5)),
        "b": B("wall_of_dust emerald_rain aurora", (0.3, 0.8), "c", (2, 5), "fast 30"),
        "c": B("rain_of_fire cherry_blossoms deep_space", (0.3, 0.8), "d", (2, 5)),
        "d": B("underwater hurricane solar_storm", (0.3, 0.8), "e", (2, 5), "fast 30"),
        "e": B("sepia nebula milk_fog", (0.3, 0.8), "rest:3 a", (2, 5)),
        "rest": B("pearl_sky held_breath", (2, 4), "-", (10, 25))}),
    _s("rubber_duck", 5, {
        "tap": B("fall3 cloudburst", (0.8, 2), "tub", (6, 15)),
        "tub": B("underwater:2 plankton", (1.5, 4), "foam:3 plug", (8, 20)),
        "foam": B("bubblegum_fog milk_fog", (1, 3), "duck plug", (6, 15)),
        "duck": B("orange_world golden_glitter", (0.6, 1.5), "plug", (3, 8)),
        "plug": B("low_mist lagoon", (1.5, 4), "-", (5, 14), "fast 10")}),
    _s("loose_cable", 6, {
        "on": B("giant_sun paper_lanterns", (0.3, 1), "off", (1, 3)),
        "off": B("ink_sky new_moon", (0.3, 1), "on2:3 kick", (1, 3)),
        "on2": B("hard_light solar_storm", (0.2, 0.8), "off2:2 kick:2", (1, 2.5)),
        "off2": B("deep_space ink_sky", (0.3, 1), "kick", (1, 2.5)),
        "kick": B("spark_storm dry_lightning", (0.4, 1), "works:3 on", (1, 2.5)),
        "works": B("pearl_sky lagoon", (2, 4), "-", (3, 8))}),
    _s("time_traveller", 5, {
        "now": B("watercolour pearl_sky", (0.5, 1.2), "past:2 future:2", (4, 10)),
        "past": B("sepia ink_painting western", (0.8, 2), "future:3 back", (2, 6), "jump 17"),
        "future": B("neon_rain vaporwave radioactive", (0.8, 2), "oops:2 back:2", (2, 6), "jump 1"),
        "oops": B("mars_storm deep_space", (0.6, 1.6), "back", (2, 6), "jump 8"),
        "back": B("dream_sequence first_light", (1.5, 4), "-", (4, 12), "to 12 10")}),
    _s("grand_finale", 4, {
        "hush": B("ink_sky held_breath", (0.6, 1.5), "one", (10, 25)),
        "one": B("golden_glitter dry_lightning", (0.6, 1.5), "two", (3, 8)),
        "two": B("crimson_aurora siren_sky spark_storm", (0.6, 1.5), "three", (3, 8), "fast 10"),
        "three": B("solar_storm phase_storm thunder_fury", (0.8, 2), "four:3 bow", (2, 5)),
        "four": B("rain_of_fire confetti", (0.8, 2), "bow", (1.5, 4)),
        "bow": B("vault_light giant_sun", (2, 5), "-", (8, 20), "to 6.5 25")}),
)
