# How it works, and how sure that is

Build 26007962 (v1.11.0-4906557). Marks: **[code]** read in the game's machine code or its decompilation, **[data]** read in the game's data tables, **[live]** seen in the running game by the authors of other published mods, **[sim]** tested here in a simulation of the rules marked [code]. Version 0.12.0 was tried in the running game by the owner and worked; the section "The light of the world" is newer.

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
- **Standing clock:** the sky is only drawn when the clock moves or a new time arrives. So it is drawn anew five times a second with `OnRep_TimeOfDay`, which does not ask whether the time is new and passes on only values that changed [code: 1411b2ec4, 1411aad80]: clouds and the way from one region to the next go on, the sun does not move. A guest's game only does this when the number it receives has changed, so with guests the time goes 0.00000012 of a day forth and back: two steps of a 32-bit number, 0.00004 degrees of sun. Unreal ignores less than 0.0001 degrees. This costs a few bytes per second and guest. (Weather needs more than that, see "A weather comes softly".)
- **Cutscenes** use the cinematic time themselves; the mod keeps its hands off meanwhile. Wishes wait until the scene is over, and the next wish builds on the one before.
- **Photo mode** has a time slider of its own. It moves only the picture of the sky, not the number in the actor, and puts the time from its beginning back at the end [code: 143ff111c, 148b7476e, 143ffe226]. A mod that draws the time it holds would take the photographer's light away five times a second. So as long as the pawn of the photo mode (`KPhotoModePawn`) exists, the mod lets go of the clock, and stories, lottery and "keep my weather" wait too. Because the number stands, the game asks for no new light there; the mod does it when the slider moves. [sim; whether the mod gets its turns while the world is paused in the photo mode is not seen yet]

## A weather comes softly

Up to 0.13.0 a weather sometimes came with a cut, above all in stories. The owner saw it in the game; the cause was found in the code. [code: 143c26eb0, 143c29ff4, 14184261a, 140f3fd67]

1. A change of weather is **a curve over the time of day**, not over seconds. For each value of the sky the game sets two marks: the old value at the time it is now, the new one at now + seconds / length of the day. What one sees is the curve at the time of the moment.
2. Beside that a timer counts real seconds. When it is over the marks are taken away, and the new value is there, wherever the clock is.
3. The next change only begins when that timer is over. A jump of the clock ends the change.

At normal speed the clock passes the second mark exactly when the timer ends: soft, as Gearbox meant it. But a clock that stands does not move along the curve at all, and the weather comes with a cut at the end; one at 0.4x gets 40 percent of the way; one at 60x is through in half a second; one that goes back stays before the first mark. About a hundred chapters of the stories do something with the clock.

The length of the day cannot be changed while a map runs, except by writing into foreign memory at a fixed address, and this mod does not do that. So **every clock goes forward at normal speed while a weather is on its way**:

- **Stories:** first the weather arrives, then the story slows, stops or hurries the clock. Where the sun used to jump, it glides there in eight seconds.
- **Frozen time, slow clocks, loops on their way back:** the sky leans ahead of the clock, at the natural pace of the sun, for at most 30 seconds per change (1.6 degrees), and then comes back in small steps. The clock itself stays where it is, and so does what is saved.
- **Fast clocks** go at the natural pace meanwhile, and then on. (Telling the game a longer time would work, too, but then its timer runs on for minutes, and a clock that comes round again in that time would find the old weather.)
- The game remembers only the last weather that waits. So ten quick clicks cost the sun no more than two.
- "Leave out the night" waits until the weather is there, unless you have clicked it just now.
- Weathers that the game draws by itself after a jump are treated the same way.
- After a cutscene or a photo the sky makes up for the time it stood.
- One case is left: whoever pulls the sun far back while a weather is arriving sees the old one until the game's timer ends, and then a cut.

Friends without the mod see the same, because their game follows the same clock. `tests/session.py` has the rule for every machine (class `Blend`) and measures the largest change from one picture to the next; `tests/test_soft.py` plays every kind of clock and the stories that move it. [sim; to be seen in the game: L10]

## The light of the world

The sun is a lamp of its own and follows the clock at once. But most of the light in the shade, and nearly all of it at night, is what the sky throws on the world, and that is a picture of its own (sky light, environment map). Making it costs the graphics card something, so Gearbox renews it only on demand (`r.Gbx.SkyLight.OnDemandSkyEnvMapUpdate`), and the demand has a rule. [code: 140fa3984, 142f8f540]

1. Whenever a value of the sky changes, the actor compares its `TimeOfDay` with the time of the last request. Is it 15 minutes of the game's day later (`SkyLightEnvMapUpdateFrequency`), about 70 seconds, or earlier, it asks for new light. The arrival of new clouds and a new weather also ask.
2. The renderer makes the picture in a round of 17 frames. Requests that come meanwhile are forgotten: the round ends by clearing the wish.
3. The sky that a round uses was looked at **when the round before ended**. The world is always one round behind.

As long as the day goes its way nobody can notice: two rounds differ by a few minutes of sun. After a jump from noon to midnight the first round still shows noon, and the next one comes 70 seconds later. With frozen time it never comes, because the time does not move any more. A mod that freezes with the "cinematic" time never moves `TimeOfDay` at all, so there the world stays lit as before in any case.

What this mod does:

- After each jump, while the clock is moved, and while a weather is on its way it calls the game's own `SkyLightComponent.GbxTriggerSkyEnvMapUpdate()`, ten times a second until three seconds after the last change: enough for two rounds even at 12 frames per second. Then it is quiet again. The three seconds are counted in frames that were really drawn: whoever makes it night and pauses the game at once, or sees it stutter, still gets the right light afterwards.
- After a jump the game also draws a new weather of its own, which takes 20 to 45 seconds to arrive [data]. So for another 45 seconds there is a request every three seconds, and a few quick ones at the end.
- A clock that runs has light that is up to half an hour of the game's day old. When it is stopped, the light is renewed once more, or it would stay like that.
- **Guests** have no mod that could ask. Their game asks by itself when the time it receives is earlier than at the last request. So after a jump the clock stands for three seconds and sinks by 0.000001 of a day with each step, 0.0004 degrees of sun: each step is a request. A clock that the mod moves (loop, own speed, real clock) rests for the same three seconds before it goes on. When a friend joins and the clock stands or moves slowly, it does so once more for him, because his sky began at another time. After the sun was pulled fast, the last request may be 14 minutes old; then the guests are sent once beyond the 15 minutes and back. [sim]
- **The way back of a loop** is a row of times that are each earlier than the last, so by the rule above every step makes new light, on every PC. It goes in steps of one second of the game's day (0.05 degrees of sun): at normal speed about 60 rounds a minute, at the slow speeds of the ready-made loops 15 to 30, instead of 190. Forward it is 2 to 10. [sim]
- A cutscene has a light of its own, and so has the photo mode. After it the mod asks once more, and with guests the clock rests once more.
- If the sun is moved by a hair while the guests' light is still on its way (less than the 1.5 minutes that matter otherwise), the rest begins anew.
- With a running clock a guest's light follows a change of **weather** as slowly as it does in the game without the mod.

`tests/session.py` has this rule for every machine; the first tests in `tests/test_light.py` show that the mistake is there without the mod's help. A frame goes in Unreal's order there: the actors, the cameras with the mod's turn, then the network.

## The weather here

- `TransitionWeatherLayer` on the actor or on a `TimeOfDayVolume` changes the weather of one region, for everybody. [code, live]
- Random changes hang on certain times of the day. A forecast with a long `MinimumDuration` is not replaced by them; only a jump of the clock draws anew. [code]
- `bLimitDuration` is compared with exactly 1, while the SDK writes 0xFF for true. The mod writes the byte itself. [code; the 0xFF was measured by bl4-fix]
- A layer name that a machine does not know is ignored, the weather before stays. [code] So friends without the weather file first get the closest vanilla weather and 0.8 seconds later a name they ignore. When somebody joins, both are sent again. [sim]
- Some new weathers change values that vanilla weathers do not set back (saturation, colour of the snow). A neutral layer goes in between.
- `TransitionBaseLayer` replaces the base sky of a zone and is sent to guests as well. [code] That is how the combinations work.
- On a map whose own weather is switched off (`bEnableWeather`) the mod switches it on before its first weather, or no guest would hear of it. The flag belongs to the map and is gone with it.

## The weather file

One small data table layer (`oak2.proto_352400`) in a pak. It adds 105 layers with own numbers to 12 skies and changes nothing the game has. Since 0.15.0 every weather is complete on every map: before, values were left out that a map's sky does not have in its list of allowed parameters (aurora, stars, dust or snow on Harmonica, on `Harp_P` and in the city; the other eight skies are unchanged, compared value by value). That list is only for Gearbox's editor: Harmonica's own layers use 135 values that are missing in it, and nothing in the running game was found that reads it. [data, code] The numbers of light, fog and air stay inside the range that Gearbox's own skies use. Sunlight goes down before the game swaps sun and moon in a dark gap at dusk, otherwise the evening would flash.

## Every sky of the game

All 23,502 levels of the game were read for their sky actors and zones [data, 0.15.0]. What came out of it:

| Map | Sky | What the mod does |
|---|---|---|
| Kairos (`World_P`), Prison (`Intro_P`) | `ToD_World_P`, 5 regions + the city's own `ToD_City` | everything |
| `Cowbell_P`, `Harmonica_P`, `VolcanoFortress_P`, `Banjo_P`, `Harp_P` | their own, with weathers | their own weathers, and the new ones |
| `Cello_P`, `Mandolin1_P`, `Tuba_P`, `Raid1_P`, `Raid2_P` | their own, without weathers | the new ones |
| `Viola_P` (Amara and the Vile Shadows) | `ToD_Viola_P`. Its forecast names the weathers of the grasslands, but the sky has none of them | the new ones, with the forecast as Gearbox meant it: rain is rain there |
| Rooms: `VaultoftheDamned_P`, `Mandolin_CoS_P`, `Viola_ElpisVile_P`, 11 houses on `Banjo_P` | a base sky of their own without any forecast | nothing, as long as the world logic is on; before 0.15.0 it snowed in there |
| Vaults, fortresses, the tower of the Timekeeper, Elpis | constant skies of their own | nothing |

`tests/test_logic.py` holds this list (`LEVELS`).

## When the game itself changes the sky

Read in the 5,053 scripts and the missions of the game [data, 0.15.0]:

- **It sets the clock**: `SetTimeOfDay` in the fight on Elpis (twice, five seconds apart), and four story missions through the fact `TimeOfDay`. Such a jump draws a new weather, and its light comes a minute late like after every jump. The mod sees that the clock stands more than 20 seconds of the day away from where it can have gone to, and does the same as after a jump of its own: light, the wanted weather again, a moment of rest for the friends' light. Only the clock itself is not set again, or a weather that the script has set together with the time would be thrown out. After a cutscene, a photo or a while without a body the clock may have stood or gone on, so anything in between is no leap. At most every five seconds, so another mod that sets the clock all the time does not make both work without end. A time that a mission sets counts; only frozen time, a loop and the real clock go before it. [sim]
- **It swaps the base sky**: `TransitionToLayer` in the fights against the Timekeeper and in the volcano (second phase). A zone's weather belongs to the forecast of the base sky it has now, so from then on a mod that looks at the old one sees nothing, asks again and again, and gives up. `WorldBaseLayerOverrides` has one entry per zone (`WorldTimeOfDayActor`, or the name of the volume) [code: 148601a78, 1486075a6, 14571d786, 140d39748]; the mod reads it once a second, only outside of the open world. [sim]
- **It switches the weather off**: three story missions set `transient.weather_enabled` to false for a part of them, which clears all weathers once [code: 14604be93, 14604bf88]. A weather you have chosen comes back after a few seconds.

## What excludes what

Many settings want the same thing: a chosen weather, a story, the lottery and the game want the sky; frozen time, a loop, the real clock, "leave out the night" and a story want the clock. Who goes first is fixed (the start page shows it), but a lower one would then be without effect, and nobody would know why.

`rules.py` holds every wish of the player as a question: what is wanted, and what would have to give way for it to have an effect. If there is something, the window shows it before anything happens; "no" changes nothing. Things that only wait and go on by themselves are no reason to ask; the page shows them with a button that ends the waiting. By key nobody can be asked: the wish counts, and the message says what gave way. In the SDK's own menu there are only settings that exclude nothing.

`tests/test_rules.py` puts the mod into random states, has random wishes and demands three things: the wish has an effect, nothing changes that was not announced, and "no" means no. [sim]

## Languages

The words are Python files with the same keys, one per language; only the one in use is loaded. The language comes from the game (`KismetInternationalizationLibrary.GetCurrentLanguage`). Names of regions and things (Welkfelder, ヴォルト, Skarbiec) are the ones the game uses in that language. The window writes in the game's own font `Industry`, which has faces for Japanese, Korean, both kinds of Chinese and Thai [data]; if it cannot be found, in the engine's. `letters.py` knows how wide the letters are, breaks lines and makes a text smaller that would not go into its place.

## The day goes on

The game does not keep the time. When the clock passes into another part of the day, it writes that one word (`Morning`, `Day`, `Evening`, `Night`) into the save, `globals.time_of_day`. Every start and every map asks for that word and puts the clock to the fixed point that belongs to it. [code: 1457bca8b registers it, 14604bd3e and 146008df6 read it; data: new characters begin with `Morning`]

A day lasts 112 minutes, its bright part alone 73. Whoever plays for less than that starts at the same point again and again and never sees a night; the Steam forum has several threads about "perpetual daytime". This mod remembers the exact time in its settings file and lets the clock go on there, as long as it is still the same part of the day. If a mission has set another one, that counts.

## What it costs

Performance and security come first with every change to this mod: each one is counted and compared with the budget before it goes in.

Each touch of the game through the SDK costs about a hundredth of a millisecond, each new part of a window about a tenth. So the mod does little and rarely: 30 short turns a second while you play, keys 30 times, a moving clock 10 times, a look whether the game is paused 4 times (only alone), a look at the world once a second, one save at most every 30 seconds.

| Counted in the simulation (`tests/cost.py`) | per frame at 60 fps | longest frame |
|---|---|---|
| playing, with or without frozen time | 0.02 ms | 0.3 ms |
| window open (most on the page Stories: 33 tiles with a switch each) | 0.2 to 0.4 ms | 0.7 ms |
| opening a page for the first time | up to 4.3 ms, for 5 to 25 frames | 4.3 ms |
| a click | | 0.2 ms |

The prices per touch are other people's measurements, so these are estimates; `wtu` measures on your PC. `tests/test_cost.py` keeps the budgets. The graphics card has little extra to do: while the sky changes, the light of the world is made in one round after the other, as Unreal does it all the time by default, and afterwards only on demand again; the new weathers use the game's own fog, light and particles within the range of the game's own skies, and the game limits by itself how often the shadows of a moving sun are drawn.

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
- Values from the settings file are checked for type and range before use, also the lottery's last draw. `tests/test_safety.py` fills all of them with rubbish and plays.
- What the mod may import and call is a fixed list in the same test (`importlib` only for the words of the language in use, from a fixed list of names). Every object of the game that is kept for longer than a frame is a weak pointer.
- [SECURITY.md](../SECURITY.md) says the same for players, and how to report something.
- As a guest the mod asks the game for nothing.
