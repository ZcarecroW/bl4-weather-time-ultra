"""Stories of the theme "nature". Real weather, as it could be outside. How a story is written: stories.py; names and first words: words/."""

from __future__ import annotations

from .stories import Beat as B
from .stories import story_of

_s = story_of("nature")

STORIES = (
    _s("summer_storm", 10, {
        "still": B("calm:2 forest_light:2 haze", (2, 5), "wind:4 ~sun", (30, 80)),
        "wind": B("fall1:3 dry_lightning:2", (1, 3), "burst:4 ~pass:2 !fury:2", (25, 50)),
        "burst": B("fall3:3 fall2:2", (3, 8), "rest:3 !fury:2", (12, 30), breathes=True),
        "fury": B("thunder_fury", (2, 6), "rest", (8, 20)),
        "pass": B("fall1:2 haze", (1, 3), "sun:2 -"),
        "rest": B("fall1:3 fall2", (2, 5), "sun:3 burst", (30, 60), breathes=True),
        "sun": B("golden_hour giant_sun honey_light", (2, 5), "-", (40, 90))}, (9, 21)),
    _s("morning_mist", 9, {
        "rise": B("fog:2 low_mist pearl_sky", (3, 7), "thin:3 ~hold dew", (60, 140)),
        "dew": B("fall1 light_snow", (1, 3), "thin", (40, 80)),
        "hold": B("fog:3 silent_ash", (2, 5), "thin", (40, 90), "slow 0.4"),
        "thin": B("first_light:2 forest_light:2 haze", (2, 6), "-", (60, 140))}, (4, 9)),
    _s("endless_drizzle", 7, {
        "grey": B("fall1", (6, 14), "more:2 grey2:2 -", (60, 120), breathes=True),
        "more": B("fall2", (3, 8), "grey2:3 -", (30, 80), breathes=True),
        "grey2": B("fall1:3 cloud_ceiling:2 fog", (4, 10), "- ~more", (40, 100), breathes=True)}),
    _s("cold_front", 7, {
        "wet": B("fall2:3 fall1", (2, 5), "turn", (30, 60), breathes=True),
        "turn": B("fall3", (1, 3), "frost:3 -", (15, 40)),
        "frost": B("snow:3 !heavy_snow:2", (4, 9), "melt:3 -", (30, 60)),
        "melt": B("cloud_ceiling:2 fall1 first_light", (2, 5), "-", (60, 120))}),
    _s("passing_shower", 12, {
        "drops": B("fall1:3 fall2", (1, 3), "- wash:2 ~sun", (15, 40)),
        "wash": B("fall2:3 !fall3", (1, 3), "sun:3 -", (12, 30)),
        "sun": B("giant_sun forest_light calm", (1, 3), "-", (20, 50))}),
    _s("pollen_waltz", 8, {
        "drift": B("honey_light:2 haze:2 pastel_dream", (3, 7), "dance:3 -", (40, 90)),
        "dance": B("pollen:2 dandelions:3 golden_hour", (3, 7), "drift - ~shower", (30, 80)),
        "shower": B("fall1", (1, 2), "-", (20, 40))}, (7, 20)),
    _s("wind_change", 7, {
        "veil": B("light_dust:3 fall1", (2, 5), "wall:3 -", (30, 70)),
        "wall": B("heavy_dust:3 dust:2", (2, 7), "settle:3 !glow", (15, 40)),
        "glow": B("ember_storm", (2, 5), "settle", (15, 40)),
        "settle": B("hourglass:2 light_dust haze", (2, 5), "-", (40, 90))}),
    _s("heavy_season", 6, {
        "front": B("fall2", (3, 6), "press", (30, 60), breathes=True),
        "press": B("fall3", (5, 12), "press2:2 lift:3", (20, 50), breathes=True),
        "press2": B("fall3:2 monsoon:2", (3, 9), "lift", (20, 50), breathes=True),
        "lift": B("cloud_ceiling:2 fog first_light", (2, 6), "-", (60, 120))}),
    _s("clearing_gold", 6, {
        "last": B("fall2 fall1:2", (1, 3), "break:4 !again", (20, 40), breathes=True),
        "again": B("fall3 fall2", (1, 3), "break", (10, 25)),
        "break": B("golden_hour:3 calm", (2, 6), "- ~linger drops", (40, 100)),
        "drops": B("golden_rain fall1:2", (1, 2), "linger -", (15, 40)),
        "linger": B("golden_hour honey_light giant_sun:2", (3, 6), "-", (30, 60), "slow 0.3")}, (15, 20)),
    _s("first_snow", 6, {
        "flakes": B("light_snow:2 snow_globe:2 diamond_dust", (2, 6), "blanket:3 pause:2 -", (50, 110)),
        "pause": B("calm fog", (1, 3), "blanket:3 -", (30, 70)),
        "blanket": B("snow:3 !blizzard", (4, 10), "hush", (30, 80)),
        "hush": B("diamond_dust:2 calm star_ocean", (3, 6), "-", (60, 120))}),
    _s("heat_lightning", 7, {
        "far": B("dry_lightning", (3, 8), "nearer:2 -:2 ~gone", (40, 90)),
        "nearer": B("dry_lightning thunder_fury:2 fall3", (2, 5), "gone", (15, 40)),
        "gone": B("calm lavender_haze low_mist first_light", (1, 3), "-", (40, 90))}, (19, 4)),
    _s("rainy_season", 7, {
        "close": B("haze:2 heat_wave", (2, 4), "pour:4 ~pass", (40, 90)),
        "pour": B("warm_downpour:3 fall2", (3, 7), "flood:2 steam:2", (20, 45), breathes=True),
        "flood": B("monsoon cloudburst:2", (3, 8), "steam", (15, 40), breathes=True),
        "steam": B("fog cloud_ceiling:2 low_mist forest_light", (2, 5), "- pour", (40, 80)),
        "pass": B("fall1", (1, 3), "-", (30, 60))}),
    _s("dust_season", 6, {
        "grit": B("light_dust:3 copper_sky", (2, 5), "wall:3 -", (40, 80)),
        "wall": B("wall_of_dust:3 heavy_dust:2", (3, 7), "after:3 !spark", (10, 30)),
        "spark": B("dirty_thunder", (1, 4), "after", (8, 20)),
        "after": B("western:2 hourglass:2 light_dust", (2, 6), "-", (50, 100))}),
    _s("first_frost", 7, {
        "still": B("diamond_dust:2 calm", (2, 5), "bite", (50, 110)),
        "bite": B("frosty_morning:3 light_snow", (3, 7), "sun:3 ~cloud", (60, 120), "slow 0.6"),
        "cloud": B("fog light_snow", (2, 4), "sun -", (40, 90)),
        "sun": B("first_light diamond_dust golden_hour", (2, 5), "-", (40, 90))}, (22, 8)),
    _s("indian_summer", 8, {
        "warm": B("indian_summer:3 honey_light", (3, 7), "leaves:3 -", (40, 90)),
        "leaves": B("indian_summer pollen", (2, 6), "gust:2 evening:2", (30, 70), breathes=True),
        "gust": B("april_squall fall1", (1, 2), "evening", (12, 30)),
        "evening": B("giant_sun golden_hour", (2, 5), "-", (40, 90), "slow 0.5")}, (9, 20)),
    _s("harvest_evening", 6, {
        "field": B("golden_hour giant_sun:2 honey_light", (2, 5), "moon:4 ~cloud", (40, 80)),
        "cloud": B("overcast fall1", (2, 4), "moon -", (30, 70)),
        "moon": B("harvest_moon", (4, 9), "mist:2 -", (50, 110), "slow 0.6"),
        "mist": B("low_mist:2 moon_halo:2 fog", (2, 5), "-", (60, 120))}, (18, 23)),
    _s("april_weather", 10, {
        "sun": B("forest_light:2 calm dandelions", (0.8, 2.5), "squall:4 cloud", (12, 30)),
        "squall": B("april_squall:3 fall2", (0.8, 2.5), "sun2:3 !sleet:2", (8, 20), breathes=True),
        "sleet": B("sleet fall3", (0.8, 2), "sun2", (8, 20)),
        "cloud": B("overcast fall1", (1, 2.5), "squall sun2", (15, 35)),
        "sun2": B("golden_hour giant_sun calm", (1, 3), "- squall", (12, 30))}),
    _s("sea_of_fog", 7, {
        "ground": B("low_mist", (3, 7), "rise:4 ~burn", (60, 130)),
        "rise": B("fog:2 milk_fog:2", (3, 8), "sea:2 burn:2", (50, 120), "slow 0.6"),
        "sea": B("milk_fog:2 ink_painting", (3, 7), "burn", (50, 110), "slow 0.3"),
        "burn": B("cathedral_light:2 forest_light first_light", (2, 6), "-", (60, 130))}, (3, 10)),
    _s("high_wind", 7, {
        "stir": B("haze overcast", (1, 3), "blow:4 -", (25, 60)),
        "blow": B("fall1:2 april_squall light_dust", (2, 6), "howl:2 drop:3", (12, 35), breathes=True),
        "howl": B("fall3 dust", (2, 5), "drop", (10, 30), breathes=True),
        "drop": B("calm watercolour:2 thin_air", (2, 5), "-", (40, 90))}),
    _s("the_big_rain", 6, {
        "smell": B("cloud_ceiling:3 haze", (2, 4), "open", (40, 80)),
        "open": B("cloudburst:3 fall3:2", (3, 8), "more:2 ease:3", (10, 25), breathes=True),
        "more": B("hurricane cloudburst:2", (2, 6), "ease", (15, 40)),
        "ease": B("fall2:2 fall1", (3, 7), "end:3 open", (40, 90), breathes=True),
        "end": B("fog golden_hour first_light forest_light", (2, 5), "-", (50, 100))}),
    _s("dog_days", 7, {
        "heat": B("heat_wave:3 giant_sun:2", (4, 9), "flicker:3 -", (50, 100), "slow 0.5"),
        "flicker": B("dry_lightning", (2, 4), "break:3 ~none", (30, 60)),
        "none": B("heat_wave giant_sun copper_sky", (2, 5), "-", (30, 70)),
        "break": B("fall3 cloudburst:2 thunder_fury", (2, 6), "cool", (8, 20)),
        "cool": B("fall1 watercolour:2", (2, 5), "-", (40, 90))}, (11, 19)),
    _s("rain_and_sun", 9, {
        "sun": B("golden_hour giant_sun", (1, 3), "both", (20, 50)),
        "both": B("april_squall:3 golden_rain", (2, 5), "sun2:3 grey", (12, 30), breathes=True),
        "grey": B("fall2 fall1", (1, 3), "sun2 -", (15, 40)),
        "sun2": B("forest_light golden_hour:2 pearl_sky", (2, 5), "- both", (25, 60))}, (7, 19)),
    _s("blossom_time", 7, {
        "bud": B("dandelions mint_morning pearl_sky", (2, 4), "fall", (40, 80)),
        "fall": B("cherry_blossoms:4 pollen", (4, 9), "gust:2 rest:2 -", (30, 70), breathes=True),
        "gust": B("cherry_blossoms", (1, 2), "rain rest", (10, 25)),
        "rain": B("fall1", (1, 3), "rest", (20, 45)),
        "rest": B("pastel_dream pearl_sky dandelions", (2, 5), "-", (40, 90))}, (6, 20)),
    _s("snow_day", 7, {
        "grey": B("cloud_ceiling:2 calm", (1, 3), "flakes", (40, 80)),
        "flakes": B("light_snow:2 snow:2", (3, 8), "thick:2 blue:2 -", (30, 70)),
        "thick": B("heavy_snow:2 snow", (3, 7), "blue", (20, 50)),
        "blue": B("diamond_dust:3 watercolour", (3, 6), "- flakes", (50, 110))}),
    _s("thaw", 6, {
        "white": B("heavy_snow snow:2", (2, 5), "wet", (30, 60)),
        "wet": B("sleet:3 fall1", (2, 6), "drip:3 !freeze", (30, 70)),
        "freeze": B("light_snow frosty_morning", (1, 4), "drip", (30, 70)),
        "drip": B("fall1:2 fog", (2, 6), "sun:3 -", (40, 80), breathes=True),
        "sun": B("first_light calm forest_light", (2, 5), "-", (40, 90))}),
    _s("dry_spell", 6, {
        "blue": B("hard_light giant_sun:2", (3, 7), "shimmer", (40, 90)),
        "shimmer": B("heat_wave:2 western", (3, 8), "dust:3 -", (40, 90)),
        "dust": B("hourglass:2 light_dust copper_sky", (2, 6), "hope:2 -", (40, 80)),
        "hope": B("cloud_ceiling dry_lightning", (1, 3), "drops nothing", (30, 60)),
        "drops": B("fall1", (0.6, 2), "-", (10, 25)),
        "nothing": B("giant_sun red_haze", (2, 4), "-", (40, 90))}),
    _s("eye_of_the_storm", 5, {
        "front": B("fall3 hurricane:3", (2, 6), "eye:4 -", (12, 30), breathes=True),
        "eye": B("pearl_sky:2 watercolour held_breath", (1, 3.5), "back:3 ~luck", (8, 20), "slow 0.4"),
        "back": B("hurricane:3 thunder_fury", (2, 6), "tail", (6, 15), breathes=True),
        "tail": B("fall2 fall1", (2, 5), "-", (30, 70), breathes=True),
        "luck": B("golden_hour first_light", (2, 5), "-", (40, 80))}),
    _s("evening_shower", 9, {
        "gold": B("golden_hour:2 honey_light", (1, 4), "shower", (30, 60)),
        "shower": B("fall2:2 golden_rain fall1", (1, 4), "glow:3 -", (12, 30), breathes=True),
        "glow": B("copper_sky lavender_haze golden_hour", (2, 5), "blue:2 -", (30, 70), "slow 0.5"),
        "blue": B("blue_hour moon_halo", (2, 4), "-", (40, 80))}, (16, 20.5)),
    _s("rain_on_the_roof", 8, {
        "first": B("fall1:3 overcast", (2, 5), "steady", (30, 70)),
        "steady": B("fall2:3 fall1:2", (5, 12), "far:2 -:2 thin", (30, 70), "slow 0.6", breathes=True),
        "far": B("fall3 cloudburst", (1, 4), "thin", (20, 50)),
        "thin": B("fog silver_shafts:2 moon_halo", (2, 6), "-", (50, 110))}, (21, 5)),
    _s("clear_and_cold", 7, {
        "sweep": B("diamond_dust:3 watercolour:2", (3, 8), "hold:3 -", (40, 90)),
        "hold": B("thin_air:2 hard_light diamond_dust", (3, 7), "glitter:2 -", (40, 90)),
        "glitter": B("frosty_morning diamond_dust light_snow", (2, 4), "-", (40, 80))}),
    _s("mountain_thunder", 5, {
        "gather": B("cloud_ceiling:2 fall1", (1, 4), "crack", (25, 60)),
        "crack": B("thundersnow:3 fall3", (2, 6), "echo:3 !again", (8, 20)),
        "again": B("ice_storm thundersnow", (1, 4), "echo", (6, 15)),
        "echo": B("dry_lightning light_snow", (1, 3), "silence", (20, 50)),
        "silence": B("diamond_dust thin_air calm", (2, 5), "-", (40, 90))}),
    _s("a_grey_day", 8, {
        "lid": B("cloud_ceiling:3 pale_sun:2 overcast", (4, 10), "drizzle:3 -", (50, 110)),
        "drizzle": B("fall1:3 low_mist", (2, 6), "lid2:2 gap:2", (30, 70), breathes=True),
        "lid2": B("cloud_ceiling:2 ink_painting", (3, 7), "- gap", (40, 80)),
        "gap": B("cathedral_light:2 forest_light", (1, 4), "-", (40, 90))}, (7, 18)),
    _s("dew_and_light", 8, {
        "dew": B("low_mist mint_morning:2 pearl_sky", (2, 6), "ray:4 ~fog", (50, 110), "slow 0.6"),
        "fog": B("fog", (2, 4), "ray -", (40, 80)),
        "ray": B("cathedral_light:2 forest_light:3", (3, 6), "day:3 -", (40, 90)),
        "day": B("dandelions watercolour calm", (2, 5), "-", (40, 90))}, (4.5, 9)),
)
