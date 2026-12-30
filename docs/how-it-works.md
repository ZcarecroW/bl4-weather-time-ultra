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
- **Standing clock:** a weather fades by a timer, but the blend is only drawn when the clock moves or a new time arrives. [code] A clock that really stands would show a new weather late or not at all. So it is nudged by 0.00001 of a day (0.07 seconds of game time) and back, five times a second. This costs a few bytes per second and guest.
- **Cutscenes** use the cinematic time themselves; the mod keeps its hands off meanwhile.

## The weather here

- `TransitionWeatherLayer` on the actor or on a `TimeOfDayVolume` changes the weather of one region, for everybody. [code, live]
- Random changes hang on certain times of the day. A forecast with a long `MinimumDuration` is not replaced by them; only a jump of the clock draws anew. [code]
- `bLimitDuration` is compared with exactly 1, while the SDK writes 0xFF for true. The mod writes the byte itself. [code; the 0xFF was measured by bl4-fix]
- A layer name that a machine does not know is ignored, the weather before stays. [code] So friends without the weather file first get the closest vanilla weather and 0.8 seconds later a name they ignore. When somebody joins, both are sent again. [sim]
- Some new weathers change values that vanilla weathers do not set back (saturation, colour of the snow). A neutral layer goes in between.
- `TransitionBaseLayer` replaces the base sky of a zone and is sent to guests as well. [code] That is how the combinations work.

## The weather file

One small data table layer (`oak2.proto_352400`) in a pak. It adds 33 layers with own numbers to 11 skies and changes nothing the game has. The numbers of light, fog and air stay inside the range that Gearbox's own skies use. Sunlight goes down before the game swaps sun and moon in a dark gap at dusk, otherwise the evening would flash.

## Security

- No network code, no files except the SDK's own settings file, no other programs, no third-party packages.
- One direct memory write: the byte 0 or 1 of a reflected bool (`set_flag` in `game.py`), at the offset the running game reports. No fixed addresses, no code patches.
- Values from the settings file are checked for type and range before use.
- As a guest the mod asks the game for nothing.
