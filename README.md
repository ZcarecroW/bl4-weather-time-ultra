# Weather & Time Ultra

Weather and time of day for your whole Borderlands 4 session, solo and in co-op. **Only the host installs it.**

[Deutsch weiter unten](#deutsch)

> **Status: alpha (0.12.0-alpha), not yet tried in the running game.** Everything was built from the game's own code and data (build 26007962, v1.11) and tested in a simulated co-op session. The first live test is still to come; what it has to prove is in [docs/live-test.md](docs/live-test.md).

![The window](docs/window.png)
*Drawn from the layout by the tests, not a screenshot from the game.*

## What it does

**Time, the same for everybody**
- Freeze time at any moment. It stands for every player, also for friends who join later.
- Choose any time, pull the sun along the time bar, rewind or fast forward while you hold a key, own speed for day and night (0 to 60x).
- Real clock of your PC, a loop between two times, or leave out the night (or the day).
- The day goes on where it stood. The game itself begins the morning, day, evening or night anew with every start and every map, so short sessions never see a night.

**58 weathers**
- 16 vanilla weathers and 14 combinations of the game's own skies: every player sees them, nobody but you needs a file.
- 24 brand-new ones: crystal air without the grey fog, a night in which you can see, thunder fury, whiteout, ember storm, aurora, solar eclipse, blood moon, golden rain, acid storm, vaporwave, noir and more. They need the optional weather file.
- 4 weathers from DLC maps.

**41 weather stories**
The sky builds up, hesitates, breaks loose or simply passes by. Stories branch, take detours, end early or come back once more, so the same one never runs twice in the same way. Four moods: real nature, dread, cosmic, madness.

**Weather lottery** with your own chances and durations, or a playlist in your own order.

**World logic** (can be switched off): a storm is rain in the Fadefields, snow in the Terminus Range and dust in the Carcadia Burn, and DLC maps keep their own weather. Off: any weather anywhere.

## Who sees what

| | Host with the mod | Friend without anything | Friend with the weather file |
|---|---|---|---|
| Time | yes | yes, the same | yes, the same |
| Vanilla weathers, combinations | yes | yes, the same | yes, the same |
| New weathers | yes, with the file | the closest vanilla weather | yes, the same |

The window marks every tile: green = everyone sees it, purple = with the file, blue = only in its DLC. The mod does nothing while you are a guest in somebody else's game.

## Install

1. Install the [Borderlands 4 Python SDK](https://bl-sdk.github.io/oak2-mod-db/) (oak2-mod-manager 0.3 or newer).
2. Download one of the two:
   - **Quick:** [weather_time_ultra.sdkmod](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.12.0-alpha/weather_time_ultra.sdkmod). Put it into `Borderlands 4/sdk_mods/`, do not unpack it.
   - **With the 24 new weathers:** [weather_time_ultra_with_weather_file.zip](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.12.0-alpha/weather_time_ultra_with_weather_file.zip). Unpack it into the folder `Borderlands 4`.
3. Friends who want to see the new weathers too only need [WeatherTimeUltra_999_P.pak](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.12.0-alpha/WeatherTimeUltra_999_P.pak) in `Borderlands 4/OakGame/Content/Paks/`, no SDK.
4. Start the game and press **F2** in the world. The mod is on from the first start; switch it off and on in the SDK's mod menu (`mods` in the console).

The window works with the mouse, the arrow keys and a controller (D-pad, A, B, shoulder buttons for the tabs; choose a button that opens it in the mod menu). All other keys are unbound; you find them in the same place: freeze, rewind, fast forward, day/night, next weather, surprise, tell a story, four favourites.

All versions: [Releases](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases). **Update:** close the game and replace the files.

## Remove it, without a trace

In the window: SETTINGS, **REMOVE THE MOD**, twice. Weather, clock and input go back to the game, the settings and the mod file are deleted. If you use the weather file, close the game and delete `OakGame/Content/Paks/WeatherTimeUltra_999_P.pak`: the game holds it open while it runs.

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
| The console does not open | its key is the one left of 1, `^` on a German keyboard. If it does nothing, choose another: a text file `OakGame/Binaries/Win64/Plugins/unrealsdk.user.toml` with the two lines `[unrealsdk]` and `console_key = "F1"` |
| New weathers look like normal ones | the weather file is missing or lies in the wrong folder: `OakGame/Content/Paks/`, not `~mods` |
| "Only the host controls weather and time" | you are a guest in this session |

## Good to know

- Do not run it together with another mod that controls weather or time (for example Nexus 352). Two hands on one clock do not work. Less Fog (Nexus 336) fits: it changes other values of the same table.
- Dense weather is dense: fog, ash and whiteouts do hide enemies.
- After a game update wait for a new weather file, or take the old one out. The mod itself only uses names, no addresses.
- It hardly costs anything: a few hundredths of a millisecond per frame while you play. `wtu` shows what it really takes on your PC.
- No network, no other programs, one settings file. What the mod can do and how to check a download: [SECURITY.md](SECURITY.md).
- For you and your friends. Not meant for public matchmaking.

## For the curious

- [docs/how-it-works.md](docs/how-it-works.md): why time ran on for guests in other mods, and what is done here instead.
- `python -I tests/run.py` runs all tests, without the game and without the SDK.
- The weather recipes are readable: [pack/recipes.py](pack/recipes.py). Building the pak from them needs a toolkit that is not public.

Made with the help of AI (Claude). MIT licence. Not affiliated with Gearbox or 2K. The mod contains no files of the game.

---

## Deutsch

Wetter und Tageszeit für deine ganze Borderlands-4-Sitzung, allein und im Koop. **Nur der Host installiert die Mod.**

> **Stand: Alpha (0.12.0-alpha), noch nicht im laufenden Spiel ausprobiert.** Alles entstand aus dem Code und den Daten des Spiels (Build 26007962, v1.11) und wurde in einer simulierten Koop-Sitzung getestet. Der erste Live-Test steht noch aus: [docs/live-test.md](docs/live-test.md).

- **Zeit, für alle gleich:** anhalten, frei wählen, vor- und zurückspulen, eigenes Tempo für Tag und Nacht, echte Uhr, Schleife zwischen zwei Zeiten, Nacht oder Tag auslassen. Auch wer später beitritt, sieht die angehaltene Zeit.
- **Der Tag geht weiter**, wo er stand. Das Spiel selbst fängt Morgen, Tag, Abend oder Nacht bei jedem Start und jeder Karte neu an, deshalb sieht man in kurzen Sitzungen nie eine Nacht.
- **58 Wetter:** 16 Originalwetter und 14 Kombinationen sehen alle ohne Datei. 24 ganz neue brauchen die Wetterdatei, dazu kommen 4 aus DLC-Karten.
- **41 Wettergeschichten**, die sich verzweigen, Umwege nehmen, verpuffen oder noch einmal zurückkommen.
- **Wetterlotterie** mit eigenen Chancen oder als Playlist in deiner Reihenfolge.
- **Weltlogik** (abschaltbar): Ein Sturm ist Regen in den Fadefields, Schnee in der Terminus Range und Staub im Carcadia Burn.

**Installation**
1. [Python-SDK für Borderlands 4](https://bl-sdk.github.io/oak2-mod-db/) installieren.
2. Eins von beiden herunterladen:
   - **Schnell:** [weather_time_ultra.sdkmod](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.12.0-alpha/weather_time_ultra.sdkmod) nach `Borderlands 4/sdk_mods/` legen, nicht entpacken.
   - **Mit den 24 neuen Wettern:** [weather_time_ultra_with_weather_file.zip](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.12.0-alpha/weather_time_ultra_with_weather_file.zip) in den Ordner `Borderlands 4` entpacken.
3. Freunde, die die neuen Wetter auch sehen möchten, brauchen nur [WeatherTimeUltra_999_P.pak](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases/download/v0.12.0-alpha/WeatherTimeUltra_999_P.pak) in `Borderlands 4/OakGame/Content/Paks/`, kein SDK. Ohne Datei sehen sie das ähnlichste Originalwetter.
4. Spiel starten und in der Welt **F2** drücken. Die Mod ist ab dem ersten Start eingeschaltet; aus und an geht es im Mod-Menü des SDK (`mods` in der Konsole).

Das Fenster lässt sich mit Maus, Pfeiltasten und Controller bedienen. Die Sonne kannst du auf der Zeitleiste ziehen.

**Etwas geht nicht?** `wtu` in die SDK-Konsole eingeben: Die Mod sagt dann, was sie sieht und was schiefging, auch welche andere Mod dieselbe Taste benutzt.

**Restlos entfernen:** Im Fenster unter EINSTELLUNGEN zweimal auf **MOD ENTFERNEN**. Wetter, Uhr und Eingabe gehen ans Spiel zurück, Einstellungen und Mod werden gelöscht. Nur die Wetterdatei löschst du selbst, sobald das Spiel geschlossen ist, weil das Spiel sie offen hält. Von Hand sind es genau diese drei Dateien: `sdk_mods/weather_time_ultra.sdkmod`, `sdk_mods/settings/weather_time_ultra.json` und `OakGame/Content/Paks/WeatherTimeUltra_999_P.pak`.

**Leistung und Sicherheit:** Beim Spielen kostet die Mod nur wenige hundertstel Millisekunden pro Bild. Sie nutzt kein Netzwerk, startet keine Programme und schreibt nur ihre eine Einstellungsdatei. Mehr dazu, auch wie du einen Download prüfst: [SECURITY.md](SECURITY.md).

**In deinem Spielstand steht nichts von der Mod.** Das Spiel speichert weder Wetter noch Uhrzeit, nur ob gerade Morgen, Tag, Abend oder Nacht war, mit und ohne Mod, und überschreibt das im Lauf der Zeit selbst.
