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
        "rise": B("fog low_mist:3", (3, 6), "rays:3 ~hold dew", (60, 140)),
        "dew": B("fall1 light_snow", (1, 3), "rays", (40, 80)),
        "hold": B("milk_fog:2 silent_ash", (2, 5), "rays", (40, 90), "slow 0.4"),
        "rays": B("cathedral_light:2 forest_light:2", (3, 6), "sun", (50, 110)),
        "sun": B("first_light:2 giant_sun:2", (3, 6), "clear -", (50, 110)),
        "clear": B("mint_morning:2 watercolour", (3, 5), "-", (50, 110))}, (4, 9)),
    _s("endless_drizzle", 7, {
        "grey": B("fall1", (5, 10), "steady:3 light", (60, 120), breathes=True),
        "steady": B("fall2:2 emerald_rain:2", (4, 9), "pours:2 light:2", (40, 90), breathes=True),
        "pours": B("cloudburst:2 warm_downpour:2 fall3", (2, 5), "light", (25, 60)),
        "light": B("cathedral_light:2 cloud_ceiling:2 silver_shafts:2", (3, 6), "again:3 -", (50, 110)),
        "again": B("golden_rain:2 fall1:2", (4, 8), "- ~light", (50, 110))}),
    _s("cold_front", 7, {
        "wet": B("fall2:3 fall1", (2, 5), "looms", (30, 60), breathes=True),
        "looms": B("ink_sky:2 cloud_ceiling:2", (1, 3), "turn", (30, 60)),
        "turn": B("fall3:2 thundersnow", (2, 4), "frost:3 clear", (15, 40)),
        "frost": B("snow:2 turquoise_snow:3 !ice_storm:2", (4, 9), "clear", (30, 60)),
        "clear": B("ice_moon:2 diamond_dust:3 thin_air", (3, 7), "-", (50, 110))}),
    _s("passing_shower", 12, {
        "drops": B("fall1", (1, 3), "squall:4 ~sun", (20, 45)),
        "squall": B("april_squall:3 fall2", (2, 4), "sun:3 !burst:2", (15, 35)),
        "burst": B("warm_downpour:2 thunder_fury", (1, 3), "sun", (12, 30)),
        "sun": B("giant_sun:2 forest_light:2 cathedral_light", (3, 6), "glitter:2 -", (25, 55)),
        "glitter": B("golden_rain:2 pearl_sky", (2, 5), "-", (30, 70))}),
    _s("pollen_waltz", 8, {
        "drift": B("honey_light:3 pastel_dream", (3, 6), "dance", (40, 90)),
        "dance": B("dandelions:3 cherry_blossoms:2", (3, 7), "sway:2 shower:2 -", (30, 80)),
        "sway": B("mint_morning:2 forest_light:2", (3, 6), "dance2:2 evening", (40, 80)),
        "shower": B("golden_rain:2 fall1", (1, 3), "sway evening:2", (20, 40)),
        "dance2": B("indian_summer:2 confetti", (3, 6), "evening:2 -", (30, 70)),
        "evening": B("golden_hour:2 giant_sun:2", (3, 6), "-", (40, 90), "slow 0.5")}, (7, 20)),
    _s("wind_change", 7, {
        "veil": B("light_dust:3 fall1", (2, 4), "sky", (30, 70)),
        "sky": B("western:2 copper_sky:2", (2, 5), "wall:4 -", (40, 80)),
        "wall": B("wall_of_dust:2 mars_storm:2 heavy_dust", (3, 7), "settle:3 !glow:2", (15, 40)),
        "glow": B("ember_storm:2 dirty_thunder", (2, 5), "settle", (15, 40)),
        "settle": B("hourglass:2 giant_sun:2 red_giant", (3, 6), "-", (40, 90))}),
    _s("heavy_season", 6, {
        "front": B("fall2", (3, 6), "press", (30, 60), breathes=True),
        "press": B("hurricane:2 fall3:2", (4, 8), "eye:3 press2", (20, 50)),
        "eye": B("cathedral_light:2 held_breath silver_shafts:2", (2, 4), "press2:3 ~lift", (25, 55)),
        "press2": B("thunder_fury:2 monsoon:2 cloudburst", (4, 9), "lift", (15, 40)),
        "lift": B("first_light:2 vault_light:2 cloud_ceiling", (3, 6), "-", (60, 120))}),
    _s("clearing_gold", 6, {
        "last": B("fall2 fall1:2", (1, 3), "open:4 !again", (20, 40), breathes=True),
        "again": B("fall3 cloudburst", (1, 3), "open", (10, 25)),
        "open": B("cathedral_light:2 vault_light:2", (2, 5), "gold", (40, 100)),
        "gold": B("golden_hour:2 golden_rain:3", (3, 6), "linger", (20, 50)),
        "linger": B("giant_sun:3 honey_light:2", (3, 6), "-", (30, 60), "slow 0.3")}, (15, 20)),
    _s("first_snow", 6, {
        "flakes": B("light_snow:2 snow_globe:3", (3, 6), "blanket:3 pause:2", (50, 110)),
        "pause": B("low_mist moon_halo pearl_sky", (2, 4), "blanket", (30, 70)),
        "blanket": B("snow:2 turquoise_snow:2 !blizzard", (4, 9), "hush", (30, 80)),
        "hush": B("diamond_dust:2 moonlit_snow:2 frosty_morning", (3, 6), "stars:2 -", (60, 120)),
        "stars": B("star_ocean ice_moon:2 aurora", (3, 6), "-", (50, 110))}),
    _s("heat_lightning", 7, {
        "glow": B("harvest_moon:2 lavender_haze", (2, 4), "far", (40, 80)),
        "far": B("dry_lightning", (3, 7), "nearer:3 ~gone", (40, 90)),
        "nearer": B("thunder_fury:3 dirty_thunder", (2, 5), "above:2 gone:2", (15, 40)),
        "above": B("violet_aurora:2 solar_storm:2", (3, 6), "gone", (30, 70), "slow 0.5"),
        "gone": B("moon_halo:2 lavender_haze opal_night", (3, 5), "-", (40, 90))}, (19, 4)),
    _s("rainy_season", 7, {
        "close": B("haze:2 heat_wave", (2, 4), "pour:4 ~pass", (40, 90)),
        "pour": B("warm_downpour:3 fall2", (3, 7), "flood:2 steam:2", (20, 45), breathes=True),
        "flood": B("monsoon cloudburst:2", (3, 8), "steam", (15, 40), breathes=True),
        "steam": B("fog cloud_ceiling:2 low_mist forest_light", (2, 5), "- pour", (40, 80)),
        "pass": B("fall1", (1, 3), "-", (30, 60))}),
    _s("dust_season", 6, {
        "grit": B("light_dust:3 copper_sky", (2, 4), "wall", (40, 80)),
        "wall": B("wall_of_dust:3 mars_storm:2", (3, 6), "after:2 !spark:2", (10, 30)),
        "spark": B("dirty_thunder:2 ember_storm", (2, 4), "after", (8, 20)),
        "after": B("western:2 hourglass:2", (3, 6), "sun:3 -", (50, 100)),
        "sun": B("red_giant:2 giant_sun:2 orange_world", (3, 6), "-", (40, 90), "slow 0.5")}),
    _s("first_frost", 7, {
        "still": B("diamond_dust:2 blue_hour", (2, 4), "bite", (50, 110)),
        "bite": B("frosty_morning:3 light_snow", (3, 7), "crystal:3 ~cloud", (60, 120), "slow 0.6"),
        "cloud": B("low_mist light_snow", (2, 4), "crystal", (40, 90)),
        "crystal": B("ice_moon diamond_dust:2 hard_light", (3, 6), "sun", (40, 90)),
        "sun": B("first_light:3 golden_glitter:2", (3, 6), "-", (40, 90))}, (22, 8)),
    _s("indian_summer", 8, {
        "warm": B("indian_summer:3 honey_light", (3, 6), "leaves", (40, 90)),
        "leaves": B("dandelions cherry_blossoms:2 pollen", (3, 6), "gust:2 evening:2", (30, 70)),
        "gust": B("april_squall:2 golden_rain:2", (1, 3), "evening", (12, 30)),
        "evening": B("giant_sun:2 golden_hour", (3, 5), "moon:3 -", (40, 90), "slow 0.5"),
        "moon": B("harvest_moon:3 golden_glitter", (3, 6), "-", (50, 100))}, (9, 20)),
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
        "stir": B("overcast watercolour", (1, 3), "blow", (25, 60)),
        "blow": B("april_squall:3 light_dust", (2, 6), "howl:3 drop", (12, 35)),
        "howl": B("hurricane:2 fall3 dirty_thunder", (2, 5), "eye:2 drop:2", (10, 30)),
        "eye": B("cathedral_light:2 vault_light", (2, 4), "howl2:3 drop", (20, 45)),
        "howl2": B("fall3 thunder_fury:2", (2, 4), "drop", (10, 25)),
        "drop": B("thin_air:2 watercolour:2 blue_giant", (3, 6), "-", (40, 90))}),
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
        "bud": B("dandelions mint_morning:2 pearl_sky", (2, 4), "fall", (40, 80)),
        "fall": B("cherry_blossoms", (4, 8), "gust:2 rest", (30, 70)),
        "gust": B("april_squall:2 confetti", (1, 3), "rain rest:2", (10, 25)),
        "rain": B("candy_rain golden_rain:2 fall1", (2, 4), "rest", (20, 45)),
        "rest": B("pastel_dream:2 cotton_candy first_light", (3, 5), "night:2 -", (40, 90)),
        "night": B("opal_night:2 pearl_sky", (3, 6), "-", (50, 100))}, (6, 20)),
    _s("snow_day", 7, {
        "grey": B("cloud_ceiling:2 snow_globe:2", (1, 3), "flakes", (40, 80)),
        "flakes": B("light_snow:2 snow:2", (3, 7), "thick:3 blue", (30, 70)),
        "thick": B("heavy_snow turquoise_snow:3", (3, 7), "blue", (20, 50)),
        "blue": B("blue_giant:2 diamond_dust:3", (3, 6), "evening:3 ~flakes", (50, 110)),
        "evening": B("moonlit_snow:2 golden_glitter:2 ice_moon", (3, 6), "-", (50, 110))}),
    _s("thaw", 6, {
        "white": B("heavy_snow snow:2", (2, 4), "wet", (30, 60)),
        "wet": B("sleet:3 fall1", (2, 5), "drip:3 !freeze", (30, 70)),
        "freeze": B("ice_moon frosty_morning:2", (2, 4), "drip", (30, 70)),
        "drip": B("golden_rain:2 fall1:2", (2, 5), "sun", (40, 80)),
        "sun": B("forest_light:2 mint_morning:2 first_light", (3, 6), "bloom:2 -", (40, 90)),
        "bloom": B("cherry_blossoms:2 dandelions:2", (3, 6), "-", (40, 90))}),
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
        "first": B("fall1:3 overcast", (2, 4), "steady", (30, 70)),
        "steady": B("fall2:2 warm_downpour:2", (5, 10), "far:3 thin", (30, 70), "slow 0.6"),
        "far": B("thunder_fury:2 cloudburst:2", (2, 4), "thin:3 steady2", (20, 50)),
        "steady2": B("fall1 purple_rain", (3, 6), "thin", (30, 70)),
        "thin": B("silver_shafts:2 moon_halo:2", (3, 6), "stars:2 -", (50, 110)),
        "stars": B("river_of_stars:2 opal_night", (3, 6), "-", (50, 110))}, (21, 5)),
    _s("clear_and_cold", 7, {
        "sweep": B("watercolour:2 diamond_dust:2", (3, 6), "hold", (40, 90)),
        "hold": B("thin_air:3 blue_giant:2", (3, 7), "glitter:3 crown", (40, 90)),
        "glitter": B("golden_glitter:2 frosty_morning diamond_dust", (3, 5), "crown:2 -", (40, 80)),
        "crown": B("ice_moon:2 aurora:2 star_ocean", (3, 7), "-", (50, 110), "slow 0.5")}),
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
