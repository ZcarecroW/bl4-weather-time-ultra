"""Stories of the theme "cosmic". Skies that are bigger than the world below. How a story is written: stories.py; names and first words: words/."""

from __future__ import annotations

from .stories import Beat as B
from .stories import story_of

_s = story_of("cosmic")

STORIES = (
    _s("slow_aurora", 9, {
        "dark": B("river_of_stars:2 velvet_night", (2, 4), "veil", (40, 80), "slow 0.5"),
        "veil": B("aurora", (4, 10), "crown:2 fade", (60, 140), "slow 0.25"),
        "crown": B("aurora:2 vaporwave", (3, 7), "fade", (30, 70), "stop"),
        "fade": B("star_ocean opal_night:2", (2, 5), "-", (60, 120))}, (20.5, 3)),
    _s("black_sun", 5, {
        "bite": B("giant_sun thin_air", (1, 2), "dark", (20, 40), "slow 0.3"),
        "dark": B("eclipse", (3, 6), "ring:3 !star", (15, 35), "stop"),
        "star": B("star_ocean", (1, 3), "ring", (8, 20), "jump 0"),
        "ring": B("golden_hour first_light moon_at_noon", (2, 4), "-", (15, 40), "to 13 20")}, (9.5, 16)),
    _s("star_fall", 7, {
        "clear": B("river_of_stars:2 star_ocean:2 stardust", (5, 11), "glow:3 cloud -", (50, 100), "slow 0.4"),
        "glow": B("elpis_glow:2 aurora comet_night", (3, 7), "-:2 clear2", (50, 110)),
        "cloud": B("moon_halo:2 fog", (1, 3), "clear2:2 -", (30, 60)),
        "clear2": B("river_of_stars stardust velvet_night", (3, 5), "-", (30, 70))}, (20.5, 4)),
    _s("elpis_calls", 7, {
        "light": B("elpis_glow", (3, 7), "pull:3 veil:2 -", (50, 100), "slow 0.5"),
        "veil": B("moon_halo:2 aurora", (1, 3), "pull:2 let_go", (30, 70)),
        "pull": B("elpis_glow phase_storm:2", (2, 5), "let_go", (20, 50), "stop"),
        "let_go": B("velvet_night star_ocean", (2, 4), "-", (40, 80))}, (20, 4)),
    _s("phase_breach", 6, {
        "hum": B("vaporwave dry_lightning:2", (1, 3), "breach", (20, 50)),
        "breach": B("phase_storm", (3, 7), "leak:2 close:2", (5, 15), breathes=False),
        "leak": B("vaporwave aurora", (2, 5), "breach2 close:2", (15, 40), "fast 6"),
        "breach2": B("phase_storm", (1, 3), "close", (4, 10)),
        "close": B("amethyst:2 calm", (2, 4), "-", (30, 70))}),
    _s("blue_silence", 7, {
        "blue": B("blue_hour:4 elpis_glow", (3, 7), "-:2 stars:2 deeper:2 ~mist", (40, 90), "slow 0.15"),
        "deeper": B("blue_hour aurora", (2, 5), "stars:2 -", (30, 80), "stop"),
        "mist": B("sea_of_light moon_halo", (2, 4), "stars -", (40, 80)),
        "stars": B("star_ocean:2 river_of_stars:2", (2, 5), "-", (50, 100))}, (19, 21)),
    _s("blood_moon_rise", 6, {
        "rise": B("velvet_night moon_halo", (1, 3), "red", (30, 60)),
        "red": B("blood_moon", (5, 11), "set:3 !rain", (60, 120), "slow 0.3"),
        "rain": B("blood_rain", (2, 4), "set", (15, 40)),
        "set": B("star_ocean black_pearl", (2, 4), "-", (50, 100))}, (20.5, 3)),
    _s("green_crown", 5, {
        "snow": B("light_snow:2 diamond_dust:2", (2, 5), "crown", (40, 80)),
        "crown": B("aurora", (4, 8), "gust -:2", (40, 90), "slow 0.3"),
        "gust": B("snow whiteout", (1, 3), "crown2", (10, 25)),
        "crown2": B("aurora opal_night", (3, 5), "-", (20, 50))}, (20.5, 4), "snow"),
    _s("time_slip", 5, {
        "slip": B("pearl_sky amethyst", (0.6, 1.4), "race:3 back", (10, 20), "fast 40"),
        "race": B("vaporwave oil_rainbow amethyst", (0.8, 1.6), "back", (8, 20), "fast 90"),
        "back": B("golden_hour first_light", (2, 4), "-", (20, 40), "slow 0.3")}),
    _s("between_worlds", 4, {
        "shift": B("homecoming prison_mist", (2, 5), "deeper:2 return", (15, 40)),
        "deeper": B("crater_inferno vaporwave phase_storm amethyst", (2, 5), "return", (10, 30)),
        "return": B("golden_hour first_light lagoon", (2, 4), "-", (20, 50))}, None, "grass snow desert crater"),
    _s("crimson_veil", 7, {
        "dark": B("river_of_stars velvet_night", (2, 4), "veil", (40, 80)),
        "veil": B("crimson_aurora", (4, 9), "both:2 fade", (50, 110), "slow 0.3"),
        "both": B("violet_aurora crimson_aurora blood_moon", (3, 6), "fade", (30, 70)),
        "fade": B("star_ocean blue_hour velvet_night", (2, 5), "-", (60, 120))}, (20.5, 3.5)),
    _s("violet_tide", 7, {
        "low": B("amethyst:2 blue_hour", (2, 4), "high", (40, 80)),
        "high": B("violet_aurora:3 ultraviolet", (4, 9), "wave:2 low2:2", (50, 110), "slow 0.3"),
        "wave": B("siren_sky nebula", (2, 5), "low2 high2", (25, 60)),
        "high2": B("violet_aurora", (2, 5), "low2", (30, 70)),
        "low2": B("star_ocean velvet_night:2", (2, 5), "-", (60, 120))}, (20, 4)),
    _s("solar_flare", 5, {
        "spot": B("giant_sun:2 heat_wave", (1, 3), "flare", (20, 50)),
        "flare": B("solar_storm:2 day_aurora:3", (3, 7), "lights:3 !burst", (6, 15)),
        "burst": B("spark_storm phase_storm", (1, 3), "lights", (3, 8)),
        "lights": B("aurora crimson_aurora day_aurora", (3, 7), "-", (30, 70), "slow 0.5")}),
    _s("night_at_noon", 5, {
        "dim": B("thin_air:2 haze", (1, 3), "night", (30, 60)),
        "night": B("polar_night:3 deep_space day_aurora", (4, 8), "crack:3 aurora", (30, 60), "stop"),
        "aurora": B("polar_night aurora", (2, 5), "crack", (30, 70)),
        "crack": B("first_light golden_hour", (2, 5), "-", (30, 70))}, (9, 16)),
    _s("midnight_sun", 6, {
        "late": B("velvet_night star_ocean", (1, 3), "gold", (40, 80)),
        "gold": B("midnight_sun", (5, 10), "stay:2 -", (50, 110), "slow 0.2"),
        "stay": B("midnight_sun harvest_moon", (3, 6), "sleep", (40, 80), "stop"),
        "sleep": B("opal_night blue_hour", (2, 4), "-", (50, 110))}, (21.5, 3)),
    _s("stardust", 8, {
        "one": B("river_of_stars star_ocean", (1, 4), "many", (40, 80)),
        "many": B("stardust:4 golden_glitter", (4, 9), "bright:2 -", (40, 90), "slow 0.5"),
        "bright": B("nebula stardust vault_light", (2, 5), "-", (40, 90))}, (20, 4.5)),
    _s("nebula_drift", 6, {
        "edge": B("velvet_night ultraviolet", (2, 4), "in", (40, 80)),
        "in": B("nebula", (4, 9), "heart:2 out:2", (50, 100), "slow 0.3"),
        "heart": B("nebula siren_sky phase_storm", (2, 5), "out", (25, 60), "stop"),
        "out": B("deep_space river_of_stars", (2, 5), "-", (50, 110))}, (20.5, 4)),
    _s("the_comet", 6, {
        "point": B("river_of_stars new_moon", (2, 4), "tail", (30, 70)),
        "tail": B("comet_night", (4, 8), "close:2 past:2", (30, 70), "slow 0.4"),
        "close": B("comet_night solar_storm", (1, 4), "past", (8, 20)),
        "past": B("stardust star_ocean", (2, 5), "-", (50, 100))}, (20.5, 4)),
    _s("the_red_star", 6, {
        "warm": B("red_haze giant_sun", (1, 3), "red", (40, 80)),
        "red": B("red_giant", (4, 9), "low:3 !flare", (40, 90), "slow 0.4"),
        "flare": B("solar_storm orange_world", (1, 3), "low", (6, 15)),
        "low": B("crimson_aurora red_giant ember_drift", (2, 6), "-", (50, 100))}, (8, 20)),
    _s("the_blue_star", 6, {
        "pale": B("thin_air watercolour", (1, 3), "blue", (40, 80)),
        "blue": B("blue_giant", (4, 9), "cold:2 -", (40, 90), "slow 0.4"),
        "cold": B("frosty_morning diamond_dust blue_hour", (2, 5), "-", (40, 90))}, (7, 19)),
    _s("siren_song", 7, {
        "hum": B("amethyst blue_hour lagoon", (2, 4), "song", (40, 80)),
        "song": B("siren_sky:3 violet_aurora", (3, 7), "power:2 echo:2", (30, 70), "slow 0.4"),
        "power": B("phase_storm siren_sky", (1.5, 4), "echo", (4, 12)),
        "echo": B("siren_sky amethyst aurora", (2, 6), "-", (40, 90))}),
    _s("the_vault_opens", 5, {
        "key": B("golden_glitter vault_light", (1, 3), "door", (25, 50)),
        "door": B("vault_light:3", (3, 6), "beyond:3 shut", (15, 35), "slow 0.3"),
        "beyond": B("nebula phase_storm deep_space", (2, 6), "shut:3 !guard", (6, 15), "stop"),
        "guard": B("thunder_fury rain_of_fire", (1, 3), "shut", (3, 8)),
        "shut": B("vault_light hourglass", (2, 5), "-", (15, 40))}),
    _s("jade_night", 6, {
        "leaf": B("glow_worms:2 mint_morning", (1, 3), "moon", (40, 80)),
        "moon": B("jade_moon", (4, 8), "rain:2 crown:2", (50, 100), "slow 0.4"),
        "rain": B("emerald_rain", (2, 5), "crown:2 moon2", (30, 60)),
        "crown": B("aurora:3 siren_sky", (3, 7), "moon2:2 -", (50, 100), "slow 0.4"),
        "moon2": B("sea_of_light:2 jade_moon", (3, 6), "-", (40, 80))}, (20.5, 4)),
    _s("ice_moon_rise", 6, {
        "cold": B("diamond_dust:2 frosty_morning", (1, 3), "blue", (40, 80)),
        "blue": B("polar_night:2 blue_hour:2", (2, 5), "rise", (50, 100)),
        "rise": B("ice_moon", (4, 9), "crown:2 glitter:2", (50, 110), "slow 0.3"),
        "crown": B("aurora:3 violet_aurora", (3, 7), "glitter:2 -", (50, 100), "slow 0.4"),
        "glitter": B("moonlit_snow golden_glitter diamond_dust", (2, 6), "-", (40, 90))}, (20, 4)),
    _s("deep_dark", 5, {
        "thin": B("thin_air new_moon river_of_stars", (1, 3), "space", (30, 70)),
        "space": B("deep_space:3 star_ocean", (4, 8), "drift:2 air", (30, 60), "stop"),
        "drift": B("nebula deep_space", (2, 6), "air", (40, 80), "slow 0.2"),
        "air": B("moon_halo blue_hour thin_air", (2, 4), "-", (30, 60))}),
    _s("eridium_wind", 6, {
        "taste": B("amethyst ultraviolet", (1, 3), "blow", (30, 60)),
        "blow": B("eridium_dust:3 purple_rain", (3, 7), "glow:3 !crack", (15, 40), breathes=False),
        "crack": B("phase_storm slag_storm", (1, 4), "glow", (4, 10)),
        "glow": B("amethyst violet_aurora", (2, 6), "-", (40, 90))}),
    _s("parade_of_moons", 5, {
        "amber": B("harvest_moon", (1.5, 4), "jade blue", (25, 60)),
        "jade": B("jade_moon", (1.5, 4), "blue:2 red", (20, 50)),
        "blue": B("ice_moon elpis_glow", (1.5, 4), "red:3 none", (20, 50)),
        "red": B("blood_moon", (1.5, 4), "none", (20, 50)),
        "none": B("new_moon river_of_stars", (2, 5), "-", (40, 90))}, (20.5, 3)),
    _s("gravity_leak", 4, {
        "heavy": B("held_breath amethyst", (0.8, 2), "light", (10, 25), "slow 0.1"),
        "light": B("stardust golden_glitter", (1, 3), "heavy2:2 spin", (8, 20), "fast 12"),
        "heavy2": B("ink_sky underwater", (0.8, 2), "spin", (8, 20), "stop"),
        "spin": B("nebula vaporwave", (0.6, 1.5), "calm:3 !light", (4, 12), "fast 45"),
        "calm": B("pearl_sky lagoon", (2, 4), "-", (20, 40), "slow 0.5")}),
    _s("echo_of_light", 6, {
        "flash": B("aurora violet_aurora crimson_aurora", (0.8, 2), "dark", (6, 15)),
        "dark": B("new_moon black_pearl", (0.8, 2), "flash2:3 -", (8, 20)),
        "flash2": B("siren_sky jade_moon aurora", (0.8, 2), "dark2", (8, 20)),
        "dark2": B("star_ocean velvet_night", (1.5, 4), "last -", (15, 40)),
        "last": B("aurora opal_night", (2, 6), "-", (40, 90), "slow 0.4")}, (20.5, 4)),
    _s("ring_of_fire", 5, {
        "bite": B("moon_at_noon copper_sky thin_air", (1, 3), "ring", (20, 45), "slow 0.4"),
        "ring": B("ring_of_fire", (3, 6), "diamond:3 !dark", (10, 25), "stop"),
        "dark": B("eclipse deep_space", (1.5, 4), "diamond", (6, 15)),
        "diamond": B("vault_light hard_light golden_hour", (1.5, 4), "-", (4, 12), "slow 0.5")}, (9.5, 16)),
)
