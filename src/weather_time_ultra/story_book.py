"""The stories. Moods (calm, haze, fog, fall1, fall2, fall3, wild) become the weather of the place where they are told: rain in
the Fadefields, snow in the Terminus Range, dust in the Carcadia Burn. Names of looks are in catalog.py."""

from __future__ import annotations

from .stories import Beat as B
from .stories import Story


# Looks that can stand in for each other without breaking the mood.
RELATIVES: dict[str, tuple[str, ...]] = {
    "calm": ("haze", "golden_hour", "clear"), "haze": ("calm", "golden_hour", "pastel_dream", "fall1"), "fog": ("silent_ash", "haze", "fall1"),
    "fall1": ("haze", "fall2", "fog"), "fall2": ("fall1", "fall3"), "fall3": ("fall2", "thunder_fury", "wild"),
    "pollen": ("pastel_dream", "golden_hour"), "golden_hour": ("haze", "calm", "pastel_dream"), "pastel_dream": ("golden_hour", "haze"),
    "light_snow": ("snow", "calm", "fog"), "snow": ("light_snow", "heavy_snow"), "heavy_snow": ("snow", "whiteout"), "whiteout": ("heavy_snow", "silent_ash"),
    "light_dust": ("haze", "dust"), "dust": ("light_dust", "heavy_dust"), "heavy_dust": ("dust", "ember_storm"), "ember_storm": ("heavy_dust", "volcanic_ash"),
    "volcanic_ash": ("silent_ash", "ember_storm"), "silent_ash": ("fog", "volcanic_ash"), "dry_lightning": ("fall3", "calm", "thunder_fury"),
    "thunder_fury": ("fall3", "monsoon", "dry_lightning"), "monsoon": ("thunder_fury", "fall3"), "spooky": ("fog", "blood_rain", "silent_ash"),
    "blood_rain": ("black_rain", "spooky"), "black_rain": ("blood_rain", "fall3"), "blood_moon": ("star_ocean", "spooky", "elpis_glow"),
    "star_ocean": ("aurora", "blue_hour", "elpis_glow"), "aurora": ("star_ocean", "vaporwave", "elpis_glow"), "elpis_glow": ("star_ocean", "blue_hour"),
    "blue_hour": ("star_ocean", "calm", "aurora"), "eclipse": ("blue_hour", "star_ocean"), "vaporwave": ("phase_storm", "aurora", "candy_rain"),
    "phase_storm": ("vaporwave", "dry_lightning"), "golden_rain": ("golden_hour", "candy_rain"), "candy_rain": ("pastel_dream", "golden_rain", "vaporwave"),
    "acid_storm": ("poison", "thunder_fury", "vaporwave"), "poison": ("acid_storm", "fog"), "noir": ("black_rain", "fog"),
}
# What a detour between two beats looks like.
PALETTES = {
    "nature": "calm:3 haze:3 fall1:3 fall2 fog golden_hour:2 pollen dry_lightning", "dread": "fog:4 silent_ash:2 dry_lightning:2 spooky black_rain fall1 calm",
    "cosmic": "star_ocean:3 blue_hour:2 aurora vaporwave elpis_glow:2 phase_storm calm:2", "madness": "candy_rain golden_rain vaporwave noir acid_storm fall3 pastel_dream aurora heavy_dust snow",
}


def _s(name, theme, weight, en, de, say_en, say_de, beats, hours=None, climates=""):
    return Story(name, theme, weight, (en, de), (say_en, say_de), beats, hours, frozenset(climates.split()))


_NATURE = (
    _s("summer_storm", "nature", 10, "Summer Storm", "Sommergewitter", "The air stands still.", "Die Luft steht still.", {
        "still": B("calm:3 haze:2", (2, 5), "wind:4 ~sun", (30, 80)),
        "wind": B("fall1:3 dry_lightning:2", (1, 3), "burst:4 ~pass:2 !fury:2", (25, 50)),
        "burst": B("fall3:3 fall2:2", (3, 8), "rest:3 !fury:2", (12, 30), breathes=True),
        "fury": B("thunder_fury", (2, 6), "rest", (8, 20)),
        "pass": B("fall1:2 haze", (1, 3), "sun:2 -"),
        "rest": B("fall1:3 fall2", (2, 5), "sun:3 burst", (30, 60), breathes=True),
        "sun": B("golden_hour haze:2 calm", (2, 5), "-", (40, 90))}, (9, 21)),
    _s("morning_mist", "nature", 9, "Morning Mist", "Morgennebel", "The valleys are breathing.", "Die Täler atmen.", {
        "rise": B("fog", (3, 7), "thin:3 ~hold dew", (60, 140)),
        "dew": B("fall1 light_snow", (1, 3), "thin", (40, 80)),
        "hold": B("fog:3 silent_ash", (2, 5), "thin", (40, 90), "slow 0.4"),
        "thin": B("haze:3 calm:2 fall1", (2, 6), "-", (60, 140))}, (4, 9)),
    _s("endless_drizzle", "nature", 7, "Endless Drizzle", "Dauerniesel", "It simply does not stop.", "Es hört einfach nicht auf.", {
        "grey": B("fall1", (6, 14), "more:2 grey2:2 -", (60, 120), breathes=True),
        "more": B("fall2", (3, 8), "grey2:3 -", (30, 80), breathes=True),
        "grey2": B("fall1:3 fog", (4, 10), "- ~more", (40, 100), breathes=True)}),
    _s("cold_front", "nature", 7, "Cold Front", "Kaltfront", "You can see your own breath.", "Man sieht den eigenen Atem.", {
        "wet": B("fall2:3 fall1", (2, 5), "turn", (30, 60), breathes=True),
        "turn": B("fall3", (1, 3), "frost:3 -", (15, 40)),
        "frost": B("snow:3 !heavy_snow:2", (4, 9), "melt:3 -", (30, 60)),
        "melt": B("fall1 calm:2 fog", (2, 5), "-", (60, 120))}),
    _s("passing_shower", "nature", 12, "Passing Shower", "Kurzer Schauer", "Just a few drops.", "Nur ein paar Tropfen.", {
        "drops": B("fall1:3 fall2", (1, 3), "- wash:2 ~sun", (15, 40)),
        "wash": B("fall2:3 !fall3", (1, 3), "sun:3 -", (12, 30)),
        "sun": B("calm haze", (1, 3), "-", (20, 50))}),
    _s("pollen_waltz", "nature", 8, "Pollen Waltz", "Pollenwalzer", "Everything is in bloom.", "Alles blüht.", {
        "drift": B("haze:4 pastel_dream", (3, 7), "dance:3 -", (40, 90)),
        "dance": B("pollen:3 golden_hour pastel_dream", (3, 7), "drift - ~shower", (30, 80)),
        "shower": B("fall1", (1, 2), "-", (20, 40))}, (7, 20)),
    _s("wind_change", "nature", 7, "The Wind Turns", "Der Wind dreht", "Grains of sand between your teeth.", "Sand knirscht zwischen den Zähnen.", {
        "veil": B("light_dust:3 fall1", (2, 5), "wall:3 -", (30, 70)),
        "wall": B("heavy_dust:3 dust:2", (2, 7), "settle:3 !glow", (15, 40)),
        "glow": B("ember_storm", (2, 5), "settle", (15, 40)),
        "settle": B("light_dust haze", (2, 5), "-", (40, 90))}),
    _s("heavy_season", "nature", 6, "Heavy Season", "Schwere Zeit", "The sky has made up its mind.", "Der Himmel hat sich entschieden.", {
        "front": B("fall2", (3, 6), "press", (30, 60), breathes=True),
        "press": B("fall3", (5, 12), "press2:2 lift:3", (20, 50), breathes=True),
        "press2": B("fall3:2 monsoon:2", (3, 9), "lift", (20, 50), breathes=True),
        "lift": B("fall1 fog haze", (2, 6), "-", (60, 120))}),
    _s("clearing_gold", "nature", 6, "After the Rain", "Nach dem Regen", "Light breaks through.", "Licht bricht durch.", {
        "last": B("fall2 fall1:2", (1, 3), "break:4 !again", (20, 40), breathes=True),
        "again": B("fall3 fall2", (1, 3), "break", (10, 25)),
        "break": B("golden_hour:3 calm", (2, 6), "- ~linger drops", (40, 100)),
        "drops": B("golden_rain fall1:2", (1, 2), "linger -", (15, 40)),
        "linger": B("golden_hour", (3, 6), "-", (30, 60), "slow 0.3")}, (15, 20)),
    _s("first_snow", "nature", 6, "First Snow", "Erster Schnee", "Something soft on your sleeve.", "Etwas Weiches auf dem Ärmel.", {
        "flakes": B("light_snow", (2, 6), "blanket:3 pause:2 -", (50, 110)),
        "pause": B("calm fog", (1, 3), "blanket:3 -", (30, 70)),
        "blanket": B("snow:3 !blizzard", (4, 10), "hush", (30, 80)),
        "hush": B("calm:2 star_ocean", (3, 6), "-", (60, 120))}),
    _s("heat_lightning", "nature", 7, "Heat Lightning", "Wetterleuchten", "Far away, the horizon flickers.", "Weit weg flackert der Horizont.", {
        "far": B("dry_lightning", (3, 8), "nearer:2 -:2 ~gone", (40, 90)),
        "nearer": B("dry_lightning thunder_fury:2 fall3", (2, 5), "gone", (15, 40)),
        "gone": B("calm", (1, 3), "-", (40, 90))}, (19, 4)),
)

_DREAD = (
    _s("something_coming", "dread", 9, "Something Is Coming", "Etwas kommt", "The birds have stopped.", "Die Vögel sind verstummt.", {
        "hush": B("calm:2 fog", (2, 5), "creep:4 ~nothing:2", (60, 140), "slow 0.5"),
        "creep": B("fog:3 silent_ash:2", (3, 7), "flicker:3 ~nothing", (50, 100), "slow 0.3"),
        "flicker": B("dry_lightning spooky", (1, 4), "arrive:2 nothing:2", (20, 50)),
        "arrive": B("blood_rain:2 black_rain:2 !thunder_fury", (2, 6), "nothing", (6, 18)),
        "nothing": B("calm fog", (2, 5), "-", (40, 100))}),
    _s("iron_in_the_air", "dread", 8, "Iron in the Air", "Eisen in der Luft", "It smells of blood.", "Es riecht nach Blut.", {
        "taste": B("haze fall1:2", (1, 4), "red", (40, 80)),
        "red": B("blood_rain", (4, 9), "dry:2 !moon:2", (20, 60)),
        "moon": B("blood_moon", (3, 7), "dry", (20, 50), "to 0 25"),
        "dry": B("calm fog", (2, 4), "-", (60, 120))}),
    _s("white_silence", "dread", 6, "White Silence", "Weiße Stille", "You cannot hear your own steps.", "Man hört die eigenen Schritte nicht.", {
        "dim": B("light_snow fog:2", (2, 5), "white", (40, 90)),
        "white": B("whiteout:2 silent_ash:2 heavy_snow", (3, 8), "thaw:3 !deeper", (30, 60)),
        "deeper": B("whiteout", (3, 6), "thaw", (20, 50), "slow 0.2"),
        "thaw": B("calm fall1", (2, 5), "-", (60, 120))}),
    _s("the_long_night", "dread", 7, "The Long Night", "Die lange Nacht", "Morning is late today.", "Der Morgen verspätet sich heute.", {
        "stay": B("calm:2 star_ocean:2 fog", (4, 9), "deeper:3 -", (40, 90), "slow 0.15"),
        "deeper": B("spooky:2 silent_ash:2 blood_moon", (3, 8), "crack", (40, 90), "stop"),
        "crack": B("calm blue_hour", (2, 4), "-", (40, 90), "to 5.8 60")}, (21, 4)),
    _s("ash_after", "dread", 6, "What the Fire Left", "Was vom Feuer blieb", "This is not snow.", "Das ist kein Schnee.", {
        "glow": B("ember_storm:2 dry_lightning", (1, 4), "fall", (20, 50)),
        "fall": B("volcanic_ash:3 silent_ash:2", (4, 10), "thin", (30, 80)),
        "thin": B("silent_ash haze", (2, 5), "-", (60, 120))}),
    _s("whispers", "dread", 6, "Whispers", "Geflüster", "Did somebody just call you?", "Hat dich gerade jemand gerufen?", {
        "near": B("fog:2 calm", (2, 4), "voice", (50, 100)),
        "voice": B("spooky", (1, 3), "near2:2 silent -", (25, 60)),
        "near2": B("fog:2 silent_ash", (2, 4), "voice2 silent", (30, 70)),
        "voice2": B("spooky:2 blood_rain", (2, 4), "silent", (8, 25)),
        "silent": B("calm", (1, 3), "-", (30, 80))}, (18, 5)),
    _s("last_light", "dread", 6, "Last Light", "Letztes Licht", "The day leaves too early.", "Der Tag geht zu früh.", {
        "fade": B("haze calm", (1, 3), "gone", (30, 60), "to 20.1 70"),
        "gone": B("black_rain:2 fog:2 blood_moon", (3, 7), "back:3 -", (20, 60), "slow 0.2"),
        "back": B("calm haze", (2, 4), "-", (30, 70))}, (10, 18)),
    _s("red_tide", "dread", 5, "Red Tide", "Rote Flut", "It is not getting darker. It is getting redder.", "Es wird nicht dunkler. Es wird röter.", {
        "tint": B("heavy_dust ember_storm", (2, 5), "flood", (40, 80)),
        "flood": B("blood_rain", (3, 7), "ebb:3 !storm", (15, 40)),
        "storm": B("red_night blood_rain", (2, 4), "ebb", (10, 25)),
        "ebb": B("fall1 calm:2", (2, 5), "-", (50, 100))}),
    _s("hollow_fog", "dread", 7, "Hollow Fog", "Hohler Nebel", "The fog has edges.", "Der Nebel hat Kanten.", {
        "in": B("fog", (3, 6), "thick:3 out", (60, 120)),
        "thick": B("silent_ash:3 fog", (3, 8), "out:2 flash", (40, 80)),
        "flash": B("dry_lightning", (1, 2), "thick2:2 out", (6, 15)),
        "thick2": B("silent_ash", (2, 4), "out", (10, 30)),
        "out": B("calm haze", (2, 4), "-", (80, 160))}),
    _s("false_alarm", "dread", 5, "False Alarm", "Falscher Alarm", "Run.", "Lauf.", {
        "alarm": B("dry_lightning:2 black_rain", (0.6, 1.5), "hold", (3, 8)),
        "hold": B("black_rain fog", (1, 2), "shrug:3 !again", (6, 15)),
        "again": B("thunder_fury", (0.8, 2), "shrug", (3, 8)),
        "shrug": B("calm:3 golden_hour", (2, 4), "-", (10, 30))}),
)

_COSMIC = (
    _s("slow_aurora", "cosmic", 9, "Slow Aurora", "Langsames Polarlicht", "A curtain moves, high above.", "Hoch oben bewegt sich ein Vorhang.", {
        "dark": B("star_ocean calm", (2, 4), "veil", (40, 80), "slow 0.5"),
        "veil": B("aurora", (4, 10), "crown:2 fade", (60, 140), "slow 0.25"),
        "crown": B("aurora:2 vaporwave", (3, 7), "fade", (30, 70), "stop"),
        "fade": B("star_ocean calm", (2, 5), "-", (60, 120))}, (20.5, 3)),
    _s("black_sun", "cosmic", 5, "Black Sun", "Schwarze Sonne", "Noon goes out.", "Der Mittag erlischt.", {
        "bite": B("haze calm", (1, 2), "dark", (20, 40), "slow 0.3"),
        "dark": B("eclipse", (3, 6), "ring:3 !star", (15, 35), "stop"),
        "star": B("star_ocean", (1, 3), "ring", (8, 20), "jump 0"),
        "ring": B("golden_hour calm", (2, 4), "-", (15, 40), "to 13 20")}, (9.5, 16)),
    _s("star_fall", "cosmic", 7, "Falling Stars", "Sternenfall", "So many. Were they always there?", "So viele. Waren die immer da?", {
        "clear": B("star_ocean", (5, 11), "glow:2 - ~cloud", (50, 100), "slow 0.4"),
        "glow": B("elpis_glow:2 aurora", (3, 7), "-", (50, 110)),
        "cloud": B("fall1 fog", (1, 3), "clear2 -", (30, 60)),
        "clear2": B("star_ocean", (3, 5), "-", (30, 70))}, (20.5, 4)),
    _s("elpis_calls", "cosmic", 7, "Elpis Calls", "Elpis ruft", "The moon looks back.", "Der Mond schaut zurück.", {
        "light": B("elpis_glow", (3, 7), "pull:3 veil:2 -", (50, 100), "slow 0.5"),
        "veil": B("fog aurora blue_hour", (1, 3), "pull:2 let_go", (30, 70)),
        "pull": B("elpis_glow phase_storm:2", (2, 5), "let_go", (20, 50), "stop"),
        "let_go": B("calm star_ocean", (2, 4), "-", (40, 80))}, (20, 4)),
    _s("phase_breach", "cosmic", 6, "Phase Breach", "Phasenbruch", "The sky has a crack.", "Der Himmel hat einen Riss.", {
        "hum": B("vaporwave dry_lightning:2", (1, 3), "breach", (20, 50)),
        "breach": B("phase_storm", (3, 7), "leak:2 close:2", (5, 15), breathes=False),
        "leak": B("vaporwave aurora", (2, 5), "breach2 close:2", (15, 40), "fast 6"),
        "breach2": B("phase_storm", (1, 3), "close", (4, 10)),
        "close": B("calm haze", (2, 4), "-", (30, 70))}),
    _s("blue_silence", "cosmic", 7, "Blue Silence", "Blaue Stille", "One long breath between day and night.", "Ein langer Atemzug zwischen Tag und Nacht.", {
        "blue": B("blue_hour:4 elpis_glow", (3, 7), "-:2 stars:2 deeper:2 ~mist", (40, 90), "slow 0.15"),
        "deeper": B("blue_hour aurora", (2, 5), "stars:2 -", (30, 80), "stop"),
        "mist": B("fog haze", (2, 4), "stars -", (40, 80)),
        "stars": B("star_ocean:3 aurora", (2, 5), "-", (50, 100))}, (19, 21)),
    _s("blood_moon_rise", "cosmic", 6, "Blood Moon Rising", "Blutmond", "Nobody sleeps tonight.", "Heute Nacht schläft niemand.", {
        "rise": B("calm haze", (1, 3), "red", (30, 60)),
        "red": B("blood_moon", (5, 11), "set:3 !rain", (60, 120), "slow 0.3"),
        "rain": B("blood_rain", (2, 4), "set", (15, 40)),
        "set": B("star_ocean calm", (2, 4), "-", (50, 100))}, (20.5, 3)),
    _s("green_crown", "cosmic", 5, "Green Crown", "Grüne Krone", "Snow, and light in every flake.", "Schnee, und Licht in jeder Flocke.", {
        "snow": B("light_snow:3 calm", (2, 5), "crown", (40, 80)),
        "crown": B("aurora", (4, 8), "gust -:2", (40, 90), "slow 0.3"),
        "gust": B("snow whiteout", (1, 3), "crown2", (10, 25)),
        "crown2": B("aurora", (3, 5), "-", (20, 50))}, (20.5, 4), "snow"),
    _s("time_slip", "cosmic", 5, "Time Slip", "Zeitrutsch", "Was it not brighter a moment ago?", "War es nicht eben noch heller?", {
        "slip": B("calm haze", (0.6, 1.4), "race:3 back", (10, 20), "fast 40"),
        "race": B("vaporwave calm fall1", (0.8, 1.6), "back", (8, 20), "fast 90"),
        "back": B("calm golden_hour", (2, 4), "-", (20, 40), "slow 0.3")}),
    _s("between_worlds", "cosmic", 4, "Between Worlds", "Zwischen den Welten", "This is not the sky you know.", "Das ist nicht der Himmel, den du kennst.", {
        "shift": B("homecoming prison_mist", (2, 5), "deeper:2 return", (15, 40)),
        "deeper": B("crater_inferno vaporwave phase_storm", (2, 5), "return", (10, 30)),
        "return": B("calm", (2, 4), "-", (20, 50))}, None, "grass snow desert crater"),
)

_MADNESS = (
    _s("four_seasons", "madness", 6, "Four Seasons at Once", "Alle vier Jahreszeiten", "Spring! No, wait.", "Frühling! Nein, warte.", {
        "spring": B("pollen", (1, 2.5), "summer", (8, 20), "to 9 15"),
        "summer": B("golden_hour thunder_fury", (1, 2.5), "autumn", (8, 20), "to 15 15"),
        "autumn": B("fog heavy_rain", (1, 2.5), "winter", (8, 20), "to 19 15"),
        "winter": B("heavy_snow whiteout", (1.5, 3), "- !spring", (8, 20), "to 23 15")}),
    _s("gold_rush", "madness", 7, "Gold Rush", "Goldrausch", "Money from the sky! Sort of.", "Geld vom Himmel! So ungefähr.", {
        "glitter": B("golden_hour haze", (0.8, 2), "rush:4 fools", (15, 30)),
        "fools": B("heavy_dust pollen", (0.8, 1.5), "rush", (8, 18)),
        "rush": B("golden_rain", (2, 6), "- broke:2 !more fools", (8, 20)),
        "more": B("golden_rain", (2, 4), "broke", (5, 10), "to 19 12"),
        "broke": B("black_rain fall1", (1, 2.5), "-", (10, 25))}),
    _s("candy_crash", "madness", 6, "Candy Crash", "Zuckerschock", "It tastes of strawberries. Do not lick it.", "Schmeckt nach Erdbeere. Nicht ablecken.", {
        "sweet": B("pastel_dream", (1, 3), "rain", (15, 40)),
        "rain": B("candy_rain:4 golden_rain", (2, 5), "crash:3 rush:2 -", (10, 25)),
        "rush": B("vaporwave candy_rain phase_storm", (1, 2), "crash:2 rain", (4, 10), "fast 20"),
        "crash": B("noir acid_storm black_rain", (1, 3), "- ~sorry", (5, 12)),
        "sorry": B("pastel_dream calm", (2, 4), "-", (20, 40))}),
    _s("toxic_party", "madness", 6, "Toxic Party", "Giftparty", "Bring your own gas mask.", "Gasmaske bitte selbst mitbringen.", {
        "doors": B("poison fog", (1, 2), "floor", (12, 30)),
        "floor": B("acid_storm", (1, 3), "drop:2 lights:2", (6, 15)),
        "lights": B("vaporwave phase_storm", (0.6, 1.5), "floor2:2 drop", (4, 9), "fast 30"),
        "floor2": B("acid_storm candy_rain", (1, 2), "drop -", (4, 9)),
        "drop": B("thunder_fury", (1, 2), "-", (3, 8))}),
    _s("mixtape", "madness", 5, "Claptrap's Mixtape", "Claptraps Mixtape", "Who gave him the remote?", "Wer hat ihm die Fernbedienung gegeben?", {
        "one": B("candy_rain golden_rain acid_storm vaporwave", (0.7, 1.6), "two", (4, 10)),
        "two": B("noir blood_rain whiteout aurora", (0.7, 1.6), "three", (4, 10), "fast 25"),
        "three": B("golden_rain vaporwave spooky heavy_dust", (0.7, 1.6), "four:2 -", (4, 10)),
        "four": B("calm thunder_fury candy_rain", (1, 2), "-", (6, 15), "jump 12")}),
    _s("neon_weekend", "madness", 6, "Neon Weekend", "Neon-Wochenende", "Somewhere, a synthesizer.", "Irgendwo spielt ein Synthesizer.", {
        "sunset": B("vaporwave:3 golden_hour", (2, 5), "drive:3 rain:2 -", (15, 40), "to 19.7 30"),
        "drive": B("vaporwave:2 phase_storm aurora", (2, 5), "rain:2 dawn -:2", (10, 30), "stop"),
        "rain": B("candy_rain:2 noir", (1, 3), "drive dawn -", (6, 18)),
        "dawn": B("pastel_dream calm", (2, 4), "-", (20, 50), "to 6.5 40")}),
    _s("sky_roulette", "madness", 4, "Sky Roulette", "Himmelsroulette", "Place your bets.", "Einsätze bitte.", {
        "spin": B("calm fall1 heavy_dust snow fog", (0.4, 0.9), "spin2", (3, 7), "fast 60"),
        "spin2": B("aurora acid_storm rain pollen", (0.4, 0.9), "spin3", (3, 7), "fast 40"),
        "spin3": B("blood_rain golden_rain spooky", (0.4, 0.9), "win", (3, 7), "fast 20"),
        "win": B("golden_rain aurora thunder_fury noir calm", (2, 5), "-", (5, 12))}),
    _s("angry_sky", "madness", 6, "The Sky Is Angry", "Der Himmel ist sauer", "What did you do?!", "Was hast du getan?!", {
        "grumble": B("fall2 dry_lightning", (1, 2), "rage", (8, 20)),
        "rage": B("thunder_fury acid_storm ember_storm", (1.5, 4), "sulk:2 rage2:2", (3, 8)),
        "rage2": B("whiteout heavy_dust black_rain", (1, 3), "sulk", (3, 8)),
        "sulk": B("fall1", (2, 5), "-", (30, 60), breathes=True)}),
    _s("noir_case", "madness", 6, "Noir: Case 13", "Noir: Fall 13", "The rain washed away every clue.", "Der Regen spülte jede Spur fort.", {
        "office": B("noir", (3, 7), "twist:2 chase:2 -", (6, 15), "to 22 20"),
        "chase": B("thunder_fury noir fog", (1, 3), "twist:2 closed", (3, 8)),
        "twist": B("blood_rain golden_rain spooky", (0.6, 1.4), "closed:3 chase", (2, 6)),
        "closed": B("noir:3 blue_hour", (2, 4), "-", (3, 8))}),
    _s("rewind_day", "madness", 4, "Rewind", "Zurückgespult", "Let us try that again.", "Das probieren wir noch mal.", {
        "stop": B("haze calm", (0.2, 0.5), "back", (3, 6), "stop"),
        "back": B("vaporwave noir", (0.5, 1), "again", (4, 9), "to 7 30"),
        "again": B("pollen calm", (2, 4), "- !stop", (10, 25))}, (11, 19)),
)

BOOK: dict[str, Story] = {story.name: story for story in (*_NATURE, *_DREAD, *_COSMIC, *_MADNESS)}
