# Weather & Time Ultra

Weather and time of day for your whole Borderlands 4 session, solo and in co-op. **Only the host installs it.**

**[Guide, all weathers to try in the browser, downloads](https://zcarecrow.github.io/bl4-weather-time-ultra/)** | **[Anleitung auf Deutsch](https://zcarecrow.github.io/bl4-weather-time-ultra/de/)**

[Deutsch weiter unten](#deutsch)

> **Status: alpha (0.18.0-alpha).** Earlier versions were tried in the running game, 0.17.0 only for a short time. What is new has so far only been tested in a simulated co-op session. Built from the game's own code and data (build 26007962, v1.11). What the live test has to prove: [docs/live-test.md](docs/live-test.md).

![The window: point at a button and the column on the right explains it](docs/window.png)

![A question before something else gives way](docs/question.png)
*Both drawn from the layout by the tests, not screenshots from the game.*

## What it does

**Time, the same for everybody**
- Freeze time at any moment. It stands for every player, also for friends who join later.
- Choose any time, pull the sun along the time bar, rewind or fast forward while you hold a key, own speed for day and night (0 to 60x).
- Real clock of your PC, a loop between two times, or leave out the night (or the day).
- **The world gets as dark as the sky.** After a jump from day to night the game itself leaves the world lit as before, for minutes, or for ever when time stands still. The mod asks the game for the right light.
- 18 times of day and 9 ready-made loops: endless sunset, always night, a day in ten minutes.
- The day goes on where it stood. The game itself begins the morning, day, evening or night anew with every start and every map, so short sessions never see a night.

**210 weathers**
- 16 vanilla weathers and 60 combinations of the game's own skies: every player sees them, nobody but you needs a file.
- 130 brand-new ones: crystal air without the grey fog, a night in which you can see, thunder fury, hurricane, wall of dust, aurora in four colours, eclipses, moons, nebula, golden rain, cherry blossoms, confetti, noir, sepia, neon rain and many more. They need the optional weather file.
- **Snow and sand settle.** In the game itself they are on the ground, on roofs and on walls from one moment to the next, as soon as a weather comes that does not belong to the region. With the mod they come slowly, first where the ground is flat, and they melt away again. How long it takes is up to you.
- They live: the rain comes in gusts, northern lights rise and sink, fog glows and fades. In most of them the sun stays low above the horizon, huge and red behind the mountains or pale in the mist, whatever the clock says.
- 36 of them were made only for the quiet hours between two stories: Giant sun, Diamond dust, Glow-worms, River of stars, Forest light, Opal night.
- The window shows the colours of each one at noon and at night before you choose it, and says when it is worth a look.
- 4 weathers from DLC maps.

**123 weather stories**
The sky builds up, hesitates, breaks loose or simply passes by. Each weather gets about three minutes to be seen (your choice, from half a minute to 15), and after a storm there is time to breathe. Stories branch, take detours, end early or come back once more, so the same one never runs twice in the same way. Four moods: real nature, dread, cosmic, madness. Which of them may begin by themselves is up to you: all, one mood, or every single story with a switch of its own.

**Quiet stretches that are not dull.** Between two stories the sky rests for a while, and even then it does not look like an ordinary day: slow, gentle skies follow each other, whatever suits the place and the hour. Do you want no rest at all? Switch "Quiet stretches" off, and one story follows the other. (With the weather file everywhere; without it the open world has the combinations, and DLC maps keep the weather of the game.)

**Weather lottery** with your own chances and durations, twelve ready-made mixes (winter, storm chasers, magic nights, cinema ...), or a playlist in your own order.

**A window that explains itself.** Point at anything, and the column on the right says what it does, who sees it, and what else it would change. If two settings exclude each other, the window shows you what would have to give way, and you decide. A start page has the most important things and shows who decides about sky and clock right now.

**In every language of the game**, by itself in the one your game runs in: English, French, Italian, German, Spanish (Spain and Latin America), Brazilian Portuguese, Polish, Russian, Japanese, Korean, Chinese (simplified and traditional), Thai. The translations are made with AI; [better words are welcome](src/weather_time_ultra/words).

**World logic** (can be switched off): a storm is rain in the Fadefields, snow in the Terminus Range and dust in the Carcadia Burn, DLC maps keep their own weather, and halls and vaults stay dry. Off: any weather anywhere.

## Who sees what

| | Host with the mod | Friend without anything | Friend with the weather file |
|---|---|---|---|
| Time | yes | yes, the same | yes, the same |
| Vanilla weathers, combinations | yes | yes, the same | yes, the same |
| New weathers | yes, with the file | the closest vanilla weather, and where it helps the sky of another region below it | yes, the same |

The window marks every tile: green = everyone sees it, purple = with the file, blue = only in its DLC. While you are a guest in somebody else's game the mod changes nothing for anybody; it only lets snow and sand settle softly in your own picture.

## Install

Step by step, with every folder: [the installation guide](https://zcarecrow.github.io/bl4-weather-time-ultra/install/). In short:

1. Install the [Borderlands 4 Python SDK](https://bl-sdk.github.io/oak2-mod-db/) (oak2-mod-manager 0.3 or newer).
2. Download one of the two:
   - **Quick:** [weather_time_ultra.sdkmod](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.18.0-alpha/weather_time_ultra.sdkmod). Put it into `Borderlands 4/sdk_mods/`, do not unpack it.
   - **With the 130 new weathers:** [weather_time_ultra_with_weather_file.zip](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.18.0-alpha/weather_time_ultra_with_weather_file.zip). Unpack it into the folder `Borderlands 4`.
3. Friends who want to see the new weathers too only need [WeatherTimeUltra_999_P.pak](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.18.0-alpha/WeatherTimeUltra_999_P.pak) in `Borderlands 4/OakGame/Content/Paks/`, no SDK.
4. Start the game and press **F2** in the world. The mod is on from the first start; switch it off and on in the SDK's mod menu (`mods` in the console).

The window works with the mouse, the arrow keys and a controller (D-pad, A, B, shoulder buttons for the tabs; choose a button that opens it in the mod menu). All other keys are unbound; you find them in the same place: freeze, rewind, fast forward, day/night, next weather, surprise, tell a story, four favourites.

All versions: [Releases](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases). **Update:** Settings, "Check for updates" says whether there is a newer one. Then close the game and replace the files, the weather file too. Your settings carry over by themselves, from every older version.

## Remove it, without a trace

In the window: Settings, **Remove the mod**, twice. Weather, clock and input go back to the game, the settings and the mod file are deleted. If you use the weather file, close the game and delete `OakGame/Content/Paks/WeatherTimeUltra_999_P.pak`: the game holds it open while it runs.

By hand, with the game closed, it is these three files, and there are no others:

- `sdk_mods/weather_time_ultra.sdkmod`
- `sdk_mods/settings/weather_time_ultra.json`
- `OakGame/Content/Paks/WeatherTimeUltra_999_P.pak`

**In your save there is nothing of the mod.** The game never stores weather or clock, only whether it was morning, day, evening or night, with or without a mod, and overwrites that as time goes by. [What exactly is written where](docs/how-it-works.md#what-stays-behind-when-the-mod-is-gone).

## It does not work?

Type `wtu` into the SDK console. The mod then says what it sees: host or guest, the sky of the map, whether the weather file was found, which other mods use the same keys, and what went wrong. The same text is in `OakGame/Binaries/Win64/Plugins/unrealsdk.log`, lines with `[wtu]`. Please add it to every report.

| | |
|---|---|
| Nothing happens on F2 | another mod may use F2: `wtu` names it. Choose another key in the mod menu |
| The console does not open | on an English keyboard it is the key left of 1, pressed twice. **On most other keyboards that key does nothing** (German, French, Spanish, Nordic ...): put [this file](https://zcarecrow.github.io/bl4-weather-time-ultra/files/unrealsdk.user.toml) into `OakGame/Binaries/Win64/Plugins`, then it is F1. [More, with a test for your keyboard](https://zcarecrow.github.io/bl4-weather-time-ultra/console/) |
| New weathers look like normal ones | the weather file is missing or lies in the wrong folder: `OakGame/Content/Paks/`, not `~mods` |
| "Only the host controls weather and time" | you are a guest in this session |

## Good to know

- Do not run it together with another mod that controls weather or time (for example Nexus 352). Two hands on one clock do not work. Less Fog (Nexus 336) fits: it changes other values of the same table.
- **Photo mode:** the mod lets go of the clock as long as you are in it, so its own time slider works, and the sky does not change before you press the button.
- Alone, the game stands still in its menus. Weather, stories, lottery and clock wait with it.
- Dense weather is dense: fog, ash and whiteouts do hide enemies.
- After a game update wait for a new weather file, or take the old one out. The mod itself only uses names, no addresses.
- It hardly costs anything: a few hundredths of a millisecond per frame while you play. `wtu` shows what it really takes on your PC.
- One settings file, and one use of the network: when you press "Check for updates", the mod asks GitHub for the number of the newest version. Never by itself, nothing about you is sent, nothing is downloaded. What the mod can do and how to check a download: [SECURITY.md](SECURITY.md).
- For you and your friends. Not meant for public matchmaking.

## For the curious

- [docs/how-it-works.md](docs/how-it-works.md): why time ran on for guests in other mods, and what is done here instead.
- `python -I tests/run.py` runs all tests, without the game and without the SDK.
- The weather recipes are readable: [pack/recipes.py](pack/recipes.py). Building the pak from them needs a toolkit that is not public.

Made with the help of AI (Claude). MIT licence. Not affiliated with Gearbox or 2K. The mod contains no files of the game.

---

## Deutsch

Wetter und Tageszeit für deine ganze Borderlands-4-Sitzung, allein und im Koop. **Nur der Host installiert die Mod.**

> **Stand: Alpha (0.18.0-alpha).** Frühere Versionen wurden im laufenden Spiel ausprobiert, 0.17.0 nur kurz. Das Neue ist bisher nur in einer simulierten Koop-Sitzung getestet. Was der Live-Test zeigen muss: [docs/live-test.md](docs/live-test.md).

- **Zeit, für alle gleich:** anhalten, frei wählen, vor- und zurückspulen, eigenes Tempo für Tag und Nacht, echte Uhr, Schleife zwischen zwei Zeiten, Nacht oder Tag auslassen. Auch wer später beitritt, sieht die angehaltene Zeit.
- **Die Welt wird so dunkel wie der Himmel.** Nach einem Sprung vom Tag in die Nacht lässt das Spiel selbst die Welt minutenlang taghell, bei angehaltener Zeit sogar für immer. Die Mod fordert beim Spiel das richtige Licht an.
- **18 Tageszeiten und 9 fertige Schleifen:** endloser Sonnenuntergang, immer Nacht, ein Tag in zehn Minuten.
- **Der Tag geht weiter**, wo er stand. Das Spiel selbst fängt Morgen, Tag, Abend oder Nacht bei jedem Start und jeder Karte neu an, deshalb sieht man in kurzen Sitzungen nie eine Nacht.
- **210 Wetter:** 16 Originalwetter und 60 Kombinationen sehen alle ohne Datei. 130 ganz neue brauchen die Wetterdatei, dazu kommen 4 aus DLC-Karten. Das Fenster zeigt die Farben eines Wetters am Mittag und in der Nacht, bevor du es wählst. Die neuen leben: Regen kommt in Böen, Nordlichter schwellen an und ab, und in den meisten steht die Sonne tief über dem Horizont, egal wie spät es ist.
- **Schnee und Sand legen sich.** Im Spiel selbst sind sie von einem Augenblick zum nächsten auf Boden, Dächern und Wänden, sobald ein Wetter kommt, das nicht in die Gegend gehört. Mit der Mod kommen sie langsam, zuerst dort, wo der Boden flach ist, und schmelzen auch wieder weg. Wie lange das dauert, bestimmst du.
- **123 Wettergeschichten**, die sich verzweigen, Umwege nehmen, verpuffen oder noch einmal zurückkommen. Jedes Wetter bekommt etwa drei Minuten, um zu wirken (einstellbar von einer halben bis 15), und nach einem Sturm darfst du durchatmen. Welche von allein beginnen dürfen, bestimmst du: alle, eine der vier Arten oder jede einzelne Geschichte mit einem eigenen Schalter.
- **Ruhige Phasen, die nicht langweilen.** Zwischen zwei Geschichten ruht der Himmel, und selbst dann sieht er nicht nach einem gewöhnlichen Tag aus. 36 Wetter sind nur dafür gemacht: Riesensonne, Diamantstaub, Glimmwürmer, Sternenfluss, Lichtermeer. Willst du gar keine Pause, schalte „Ruhige Phasen“ aus, dann folgt eine Geschichte auf die andere.
- **Wetterlotterie** mit eigenen Chancen, zwölf fertigen Mischungen oder als Playlist in deiner Reihenfolge.
- **Ein Fenster, das sich selbst erklärt:** Zeig auf etwas, und die Spalte rechts sagt, was es tut, wer es sieht und was sich sonst noch ändert. Schließen sich zwei Einstellungen aus, zeigt dir das Fenster, was weichen müsste, und du entscheidest.
- **In allen 14 Sprachen des Spiels**, von allein in der, in der dein Spiel läuft.
- **Weltlogik** (abschaltbar): Ein Sturm ist Regen in den Welkfeldern, Schnee in der Terminus-Weite und Staub im Ödland von Carcadia, und in Hallen und Kammern bleibt es trocken.

**Installation** (Schritt für Schritt in [der Anleitung](https://zcarecrow.github.io/bl4-weather-time-ultra/de/install/))
1. [Python-SDK für Borderlands 4](https://bl-sdk.github.io/oak2-mod-db/) installieren.
2. Eins von beiden herunterladen:
   - **Schnell:** [weather_time_ultra.sdkmod](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.18.0-alpha/weather_time_ultra.sdkmod) nach `Borderlands 4/sdk_mods/` legen, nicht entpacken.
   - **Mit den 130 neuen Wettern:** [weather_time_ultra_with_weather_file.zip](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.18.0-alpha/weather_time_ultra_with_weather_file.zip) in den Ordner `Borderlands 4` entpacken.
3. Freunde, die die neuen Wetter auch sehen möchten, brauchen nur [WeatherTimeUltra_999_P.pak](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.18.0-alpha/WeatherTimeUltra_999_P.pak) in `Borderlands 4/OakGame/Content/Paks/`, kein SDK. Ohne Datei sehen sie das ähnlichste Originalwetter, und wo es hilft, darunter den Himmel einer anderen Gegend.
4. Spiel starten und in der Welt **F2** drücken. Die Mod ist ab dem ersten Start eingeschaltet; aus und an geht es im Mod-Menü des SDK (`mods` in der Konsole).

Das Fenster lässt sich mit Maus, Pfeiltasten und Controller bedienen. Die Sonne kannst du auf der Zeitleiste ziehen.

**Fotomodus:** Solange du darin bist, lässt die Mod die Uhr los. Sein eigener Zeitregler geht also, und der Himmel ändert sich nicht, bevor du abdrückst.

**Die Konsole** geht mit einer deutschen Tastatur nicht von allein auf: weder `^` noch `Ö`. [So bekommt sie eine andere Taste](https://zcarecrow.github.io/bl4-weather-time-ultra/de/console/).

**Etwas geht nicht?** `wtu` in die SDK-Konsole eingeben: Die Mod sagt dann, was sie sieht und was schiefging, auch welche andere Mod dieselbe Taste benutzt.

**Restlos entfernen:** Im Fenster unter "Einstellungen" zweimal auf **Mod entfernen**. Wetter, Uhr und Eingabe gehen ans Spiel zurück, Einstellungen und Mod werden gelöscht. Nur die Wetterdatei löschst du selbst, sobald das Spiel geschlossen ist, weil das Spiel sie offen hält. Von Hand sind es genau diese drei Dateien: `sdk_mods/weather_time_ultra.sdkmod`, `sdk_mods/settings/weather_time_ultra.json` und `OakGame/Content/Paks/WeatherTimeUltra_999_P.pak`.

**Aktualisieren:** Spiel schließen und beide Dateien ersetzen, die Mod und die Wetterdatei. Deine Einstellungen übernimmt die neue Version von selbst, aus jeder älteren.

**Leistung und Sicherheit:** Beim Spielen kostet die Mod nur wenige hundertstel Millisekunden pro Bild. Sie schreibt nur ihre eine Einstellungsdatei. Das Netzwerk nutzt sie für genau eine Sache: Drückst du „Nach Updates suchen“, fragt sie GitHub nach der Nummer der neuesten Version. Nie von allein, ohne etwas über dich zu senden, und heruntergeladen wird nichts. Mehr dazu, auch wie du einen Download prüfst: [SECURITY.md](SECURITY.md).

**In deinem Spielstand steht nichts von der Mod.** Das Spiel speichert weder Wetter noch Uhrzeit, nur ob gerade Morgen, Tag, Abend oder Nacht war, mit und ohne Mod, und überschreibt das im Lauf der Zeit selbst.
