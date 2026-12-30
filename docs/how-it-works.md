# How it works, and how sure that is

Build 26007962 (v1.11.0-4906557). Marks: **[code]** read in the game's machine code or its decompilation, **[data]** read in the game's data tables, **[live]** seen in the running game by the authors of other published mods, **[sim]** tested here in a simulation of the rules marked [code]. Nothing was run in the game by this project yet.

## Why time ran on for guests

One actor per map, `WorldTimeOfDayActor`, owns clock and weather.

1. Every machine counts the time by itself: `TimeOfDay += dt / cycle length`, unless `bTimeOfDayPaused` is set **on that machine**. [code]
2. The actor also has a "cinematic" time (`bUseCinematicTimeOfDay`, `CinematicTimeOfDay`). While it is on, the actor's tick does nothing at all: the host's clock stands. Both properties are not replicated. [code]
3. A mod that freezes time this way stops the host only. The host then has nothing new to send, and the guests' clocks run on. That is night for the host for ever and morning for his friends after a while. [code, sim]

What reaches the guests [code: `GetLifetimeReplicatedProps`]:

| Property | How it is sent |
|---|---|
| `TimeOfDay` | compared with the last sent value whenever the actor sends |
| `bTimeOfDayPaused`, `CycleCount`, `WorldBaseLayerOverrides` | push model: only after the game marked them as changed |
| `WorldWeatherData` | push model, and only while `bEnableWeather` is on |
| cinematic time, cycle length | never |

Writing a push-model property from Python marks nothing, so `actor.bTimeOfDayPaused = True` stays on the host. `TimeOfDayBlueprintLibrary.PauseTimeOfDay` checks for the host, calls `ForceNetUpdate`, sets the flag and marks it. That is what this mod uses.

## The clock here

- **Freeze:** `PauseTimeOfDay`, then the clock is held at the chosen fraction.
- **Jump:** `SetTimeOfDay`. It also moves the game's day events and draws a new weather, so the wanted weather is asked for again in the same moment.
- **Speed, rewind, loop, real clock:** the clock is paused and moved in small steps, ten times a second: write `TimeOfDay`, call `OnRep_TimeOfDay`, call `ForceNetUpdate`. The last two draw the sky here and on every guest without a new weather draw.
- **Standing clock:** a weather fades by a timer, but the blend is only drawn when the clock moves or a new time arrives. [code] A clock that really stands would show a new weather late or not at all. So the sky is drawn anew five times a second with `OnRep_TimeOfDay`, which does not ask whether the time is new and passes on only values that changed [code: 1411b2ec4, 1411aad80]: weather and fog move, the sun does not. A guest's game only does this when the number it receives has changed, so with guests the time goes 0.00000012 of a day forth and back: two steps of a 32-bit number, 0.00004 degrees of sun. Unreal ignores less than 0.0001 degrees. This costs a few bytes per second and guest.
- **Cutscenes** use the cinematic time themselves; the mod keeps its hands off meanwhile.

## The weather here

- `TransitionWeatherLayer` on the actor or on a `TimeOfDayVolume` changes the weather of one region, for everybody. [code, live]
- Random changes hang on certain times of the day. A forecast with a long `MinimumDuration` is not replaced by them; only a jump of the clock draws anew. [code]
- `bLimitDuration` is compared with exactly 1, while the SDK writes 0xFF for true. The mod writes the byte itself. [code; the 0xFF was measured by bl4-fix]
- A layer name that a machine does not know is ignored, the weather before stays. [code] So friends without the weather file first get the closest vanilla weather and 0.8 seconds later a name they ignore. When somebody joins, both are sent again. [sim]
- Some new weathers change values that vanilla weathers do not set back (saturation, colour of the snow). A neutral layer goes in between.
- `TransitionBaseLayer` replaces the base sky of a zone and is sent to guests as well. [code] That is how the combinations work.

## The weather file

One small data table layer (`oak2.proto_352400`) in a pak. It adds 35 layers with own numbers to 11 skies and changes nothing the game has. The numbers of light, fog and air stay inside the range that Gearbox's own skies use. Sunlight goes down before the game swaps sun and moon in a dark gap at dusk, otherwise the evening would flash.

## The day goes on

The game does not keep the time. When the clock passes into another part of the day, it writes that one word (`Morning`, `Day`, `Evening`, `Night`) into the save, `globals.time_of_day`. Every start and every map asks for that word and puts the clock to the fixed point that belongs to it. [code: 1457bca8b registers it, 14604bd3e and 146008df6 read it; data: new characters begin with `Morning`]

A day lasts 112 minutes, its bright part alone 73. Whoever plays for less than that starts at the same point again and again and never sees a night; the Steam forum has several threads about "perpetual daytime". This mod remembers the exact time in its settings file and lets the clock go on there, as long as it is still the same part of the day. If a mission has set another one, that counts.

## What it costs

Each touch of the game through the SDK costs about a hundredth of a millisecond, each new part of a window about a tenth. So the mod does little and rarely: 30 short turns a second while you play, keys 30 times, a moving clock 10 times, a look at the world once a second, one save at most every 30 seconds.

| Counted in the simulation (`tests/cost.py`) | per frame at 60 fps | longest frame |
|---|---|---|
| playing, with or without frozen time | 0.02 ms | 0.3 ms |
| window open | 0.2 to 0.4 ms | 0.7 ms |
| opening a tab for the first time | up to 4.3 ms, for 5 to 21 frames | 4.3 ms |
| a click | | 0.1 ms |

The prices per touch are other people's measurements, so these are estimates; `wtu` measures on your PC. `tests/test_cost.py` keeps the budgets. The graphics card has nothing extra to do: the new weathers use the game's own fog, light and particles within the range of the game's own skies, and the game limits by itself how often the shadows of a moving sun are drawn.

## What stays behind when the mod is gone

**In the save: nothing.** Clock, day counter, pause, weather and base skies are all marked `Transient` in the game's type data: they are never written. [data] The only thing about time in a save is the word above. The game writes it with or without a mod, only on the host's PC, and overwrites it when the next part of the day begins. The names of the new weathers appear nowhere in a save. The mod itself calls no function that saves, gives, counts or completes anything.

**On the disk: three files**, and the mod writes only the first one itself. (While saving, for a moment, a file `weather_time_ultra.new` lies beside it: it takes the old one's place in one step, so a crash cannot damage the settings.)

| File | What |
|---|---|
| `sdk_mods/settings/weather_time_ultra.json` | the settings, written by the SDK |
| `sdk_mods/weather_time_ultra.sdkmod` | the mod |
| `OakGame/Content/Paks/WeatherTimeUltra_999_P.pak` | the weather file, only if you put it there |

The lines in `unrealsdk.log` disappear with the next start: the SDK empties that file each time. [code: `logging.cpp`, `trunc`]

**REMOVE THE MOD** in the window does it in this order: weather and base skies back to the game; the clock to the time it would show if the mod had never been there, so that even the word in the save is the game's own; input free; settings file deleted, and nobody can write it again; mod file deleted; mod out of the SDK's list. Only the weather file has to wait: the game holds it open while it runs, so the mod names it and you delete it afterwards. `tests/test_leaving.py` plays an evening with everything the mod can do and then compares every file of the game folder and the state of the sky with the time before. [sim]

## Security

- No network code, no files except the SDK's own settings file, no other programs, no third-party packages. The only files it can delete are the three named above, by their exact names, and only after two clicks.
- One direct memory write: the byte 0 or 1 of a reflected bool (`set_flag` in `game.py`), at the offset the running game reports. No fixed addresses, no code patches.
- Values from the settings file are checked for type and range before use. `tests/test_safety.py` fills all of them with rubbish and plays.
- What the mod may import and call is a fixed list in the same test. Every object of the game that is kept for longer than a frame is a weak pointer.
- [SECURITY.md](../SECURITY.md) says the same for players, and how to report something.
- As a guest the mod asks the game for nothing.
