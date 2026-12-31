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
- **Frozen time, slow clocks, loops on their way back:** the sky leans ahead of the clock, at the natural pace of the sun, for at most 30 seconds per change (1.6 degrees), and then comes back in small steps. The clock itself stays where it is, and so does what is saved. (Until 0.18.0 a loop went on backwards meanwhile, at its full speed: at 60x sky and clock were 20 minutes of the day apart when the weather was there.)
- **Fast clocks** go at the natural pace meanwhile, and then on. (Telling the game a longer time would work, too, but then its timer runs on for minutes, and a clock that comes round again in that time would find the old weather.)
- The game remembers only the last weather that waits. So ten quick clicks cost the sun no more than two.
- "Leave out the night" waits until the weather is there, unless you have clicked it just now.
- Weathers that the game draws by itself after a jump are treated the same way.
- After a cutscene or a photo the sky makes up for the time it stood.
- A combination with a time of day of its own asks for its weather and moves the clock in the same moment. Forwards the weather is there with the leap; backwards it only came at the end of the timer, up to half a minute later. Since 0.18.0 it is asked for with one second, so both come together.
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
- A layer name that a machine does not know is ignored, the weather before stays. [code] So the host asks for the new weather, 0.3 seconds later for the closest vanilla one, and 0.8 seconds after that for the new one again. A friend without the file ignores the first and the third and moves to the vanilla one. Everybody else is on the way to the new one already, and the game remembers only the last weather that waits. (Up to 0.15.0 the vanilla one came first, and the host saw it for half of each change.) When somebody joins, the last two are sent again. [sim]
- Most new weathers change values that vanilla weathers do not set back (saturation, colour of the snow, the edges of figures). A neutral layer goes in between, and the next weather is only asked for when that has arrived: the game plays one after another and remembers only the last that waits, so a wish that comes too early would take its place. A jump of the clock makes the game draw a weather of its own first, so a combination brings its time of day only after its sky. [sim: `tests/test_sixth_look.py`]
- `TransitionBaseLayer` replaces the base sky of a zone and is sent to guests as well. [code] That is how the combinations work.
- On a map whose own weather is switched off (`bEnableWeather`) the mod switches it on before its first weather, or no guest would hear of it. The flag belongs to the map and is gone with it. It is not switched off again when the mod goes: in the game's code for sky and weather only one function reads it, the one that writes the list for the guests [code: 1418431ec]. The host's own sky does not depend on it, and without it his friends would keep whatever weather stood in the list last.

## What lies on the ground

Up to 0.17 snow, sand and ash were on the ground, on roofs and on walls from one picture to the next. The game does that itself wherever a weather comes that does not belong to the region (it hardly ever does so by its own choice), and the reason can only be found in its compiled shaders. [code: shaders of `M_World`, `M_World_Simple`, `M_Foliage_Grass_`, the landscapes and their far copies, `PP_SSD_Weather_All`, disassembled on 2026-12-31]

1. The sky gives four numbers, `Weather Types Global Offset`: sand, rain, snow, ash. 0.5 is "whatever the map is painted with here", 1 is "everywhere", 0 "nowhere". (The painted map has cells of 10 metres: rain in the grasslands, snow in the mountains, sand in the desert, ash in the crater.)
2. Every surface makes a **yes or no** of each number, one bit of the picture. The yes comes at 0.75, and at 0.25 where the map is painted with that kind.
3. How thickly it lies is a **second number, and all kinds share it**: the thickest one counts. For snow it follows `Snow Intensity`, for sand `Sand Storm Intensity`, both with a pattern and only on what is flat enough. For rain it follows nothing but the rain number, on every slope. In the grasslands it is always at its full value, although nobody sees it, because wet surfaces also need `Rain_Intensity`.
4. One pass over the whole picture then paints wherever there is a yes, as strongly as the second number says.

So when snow comes to the grasslands, the yes falls in the middle of the change, and at this moment the second number still stands at one half, from the rain. Snow lies there half as thick as it will ever be, everywhere, on walls, too; then it gets thinner again, and only then it grows as it should. Even flakes that are far too few to cover anything (`WTU_Stardust`) had this flash. Sand has a second reason: its pattern is so strong that it is there with the yes.

Two things help, and each works without the other:

- **The weather file** says -0.5 instead of 0 for whatever shall not be there. The game cuts it off at 0, in all 1,178 places of the shaders that were read, so nothing looks different. But on the way there the rain number is gone before the snow says yes. That is all that can be done for a friend who has the file and not the mod. It does not help the game's own `Global_Snow` and `Global_Dust`, nor weathers in which snow or sand falls together with rain, and sand still comes in patches.
- **The mod** (`cover.py`) reads the four numbers, and how hard it rains, twice a second, ten times while the weather changes, twenty times when it changes quickly. Shortly before a yes it draws the cover of this kind away, afterwards it lets it settle, in 45 seconds unless you choose something else (Settings, "Snow and sand settle"): first where the ground is flat and even, last on the slopes. Before a no it takes away what is left. A change in which something has to melt takes up to twice the time that is set, but no longer than 40 seconds because of that. It does not matter who has asked for the weather.

For this it writes four values of the same collection that no sky, script, scene or line of code of the game ever touches [data: of the 4,430 packages that use the collection all those that are no materials were searched; code: none of the names stands in the exe]:

| Value | What the mod does with it |
|---|---|
| `Snow Masking Controls` | only its second number: how steep a slope stays free of snow. High up in the mountains the materials do not ask for it, so far peaks keep their snow |
| `Sand Masking Controls` | the same, and how thickly sand lies. Patches of sand in a desert far away get thin for a moment, too |
| `OcclusionOffset` | how far below a roof the weather still reaches; far above the ground it reaches nothing. Only when the thickness is borrowed from the rain at the moment of the yes: `Global_Snow` and `Global_Dust` in the grasslands, and weathers with rain and snow or sand at once. And for the ground itself, when it would dry or get wet in one step because the rain comes from a downpour. For 10 to 25 seconds far peaks lose their snow then, and dust that blows close to the ground is hidden |
| `Weather Oclcusion Type Controls` (spelled so in the game) | its last number: wet ground near the eye asks a finer map of roofs, which knows nothing of the value before, until snow or sand says yes. It goes over to the coarse one beforehand, or puddles would vanish in that moment |

"At the moment of the yes" is calculated: all numbers of a change go evenly, so it can be seen coming. When it does not come after all, because the sky stops or turns back, nothing leaps either: the way out begins with what is there at that moment, and the shelter never opens in less than six seconds.

What belongs to a region by nature, the snow of the mountains, is not hidden before more of it comes: there the yes is always there, and the game does it softly. A weather with another kind takes it away, as in the game, and afterwards it settles again. When nobody could look in time (no body, a very long frame, the clock of the host has leapt on a guest's PC), what is there by then stays: it is never taken away again to come softly.

The sky writes its numbers with the same function that the mod calls, and only those that have changed [code: 1449cea6e, 14490d20c, 144938f46]. The collection is a copy that belongs to the running map. Nothing of it is saved, the next map begins with the game's values, and switching the mod off puts them back at once. If one of the four has another value than the game ships when the mod looks at a map for the first time (another mod, a patch), it leaves all of them alone and says so in `wtu`.

This is the only thing the mod does on the PC of a guest: their ground is their own, and nobody else can see to it. Without the mod they see it as the game does it.

`tests/surface.py` works out what one sees, spot by spot, from the arithmetic of the shaders: snow, sand and wetness, near and far. `tests/test_ground.py` lets weathers come and go in it and measures the largest step from one picture to the next, and in every random play of `tests/test_truth.py` a warden does the same. Before: 0.47 of the whole ground at once. Now: 0.01 in a tenth of a second. [sim; not yet seen in the game]

## Friends without the weather file

They cannot get the numbers of a new weather: nothing that travels through the network carries them. What does reach them is a weather of the game, a base sky, the time, and the few functions that the host may call on their controllers. So the mod tries to come as close as these allow:

- **The closest weather.** `pack/make_likeness.py` compares each new weather with every weather of the game, at noon and at midnight, in each region of the open world: colour of the sky and of the horizon, what falls and in which colour, northern lights, stars, fog, lightning. The result is `likeness.py`, a table of names. [data]
- **The sky below it.** A base sky of another region changes much more than a weather does: the sky of Elpis for a cosmic night, that of the first hours in the Fadefields for a violet one. Where it brings the numbers at least 0.2 closer (136 of 520 cases) the mod puts it over the open world, as the combinations do. The host notices little, because his new weather states nearly every value itself. It is chosen once for each weather, by the region the host stands in, so that nothing changes while he walks. Not while he is alone and has the file, and not when single regions have weathers of their own. Switch: "Similar sky for friends". The average distance is 2.55 without that sky and 2.30 with it (the first table, made by hand, had 2.97 for the weathers of that time). A calculation, not an eye. [sim]
- **A veil of colour**, a trial that is off from the start: `ClientSetCameraFade`, an ordinary function of Unreal that a server calls on a player's controller, with the main colour of the weather, at most 16 percent strong. It also reaches friends who have the file, because the host cannot know who has it. It is said again once a minute, since the game uses the same function when somebody goes down or travels, and it is taken away with the switch, on a new map, and with the mod. [code: replicated client function; sim]

## Quiet stretches, and what counts as ordinary

`wonders.py` knows which weathers look like an everyday sky, here and now: those the game itself shows all day, the new ones that are hardly different, and those whose idea only works at the other time of day (an aurora at noon, an eclipse at midnight). While stories rule the sky, no such weather is shown when there is a better one: a calm chapter becomes an aurora or a sky of honey, a light rain a golden one, and snow stays snow. What takes its place depends on the kind of the story, on the place, and on the part of the day in which it will be seen, also with a fast clock or a story that moves the sun. If the sun goes down or the host walks into another region, the weather is looked at again, at most once a minute.

Between two stories (`Director._rest`) such skies follow each other slowly, each about twice as long as a weather of a story. For them there are 36 weathers of their own (`QUIET` in `pack/recipes.py`): one idea each, nothing falls hard, nothing flashes. Without the weather file the combinations of the open world do the work, near the hour that suits them, and only those in which the same thing falls: a summer storm stays wet and the first snow white, only the sky above it is another one; on a DLC map without the file the game has nothing of the kind, and its weather stays.

The referee in `tests/test_truth.py` looks after thousands of random plays whether an ordinary sky is to be seen while stories rule.

## The weather file

One data table layer (`oak2.proto_352400`) in a pak, 5.3 MB. It adds 141 layers with own numbers to 12 skies and changes nothing the game has. Since 0.15.0 every weather is complete on every map: before, values were left out that a map's sky does not have in its list of allowed parameters (aurora, stars, dust or snow on Harmonica, on `Harp_P` and in the city; the other eight skies are unchanged, compared value by value). That list is only for Gearbox's editor: Harmonica's own layers use 135 values that are missing in it, and nothing in the running game was found that reads it. [data, code] The numbers of light, fog and air stay inside the range that Gearbox's own skies use. Sunlight goes down before the game swaps sun and moon in a dark gap at dusk, otherwise the evening would flash.

Since 0.16.0 the recipes use 18 more values of Gearbox's skies (`FRESH` in `pack/recipes.py`): size and glow of sun and moon, their shafts of light, a glow in the fog around the sun and its width, how the fog throws light forward, fog that shines by itself, a second layer of fog high above, ozone, the height of the air, how soon distance turns blue, height of the clouds, light that bounces, depth of the shadows. Two rules came with them:

- **A value that a map's own sky never states would stay behind** when our weather goes, until the next map. So `build_pack.stated` leaves such a value out on such a map (for example the height of the clouds on `Tuba_P`). What was used before 0.16.0, such as aurora and colour of the sky, is still set everywhere; on a few DLC maps (`Viola_P`, `Harp_P`, `Mandolin_P`, `Tuba_P`, the city) some of it can stay visible until the next map. That gap is old and open.
- **The sky of Elpis states six values less than the others** (glow around the sun and its width, bloom, colour of the moon, glow of the fog, stars). A weather that may lie over it for friends states all six itself (`UNSAID`, `OVER_ELPIS`). The seven combinations with that sky cannot: after a glowing weather a little of the glow may stay under them until the region has its own sky again.
- **The glow around the sun is out while the game swaps sun and moon**, from 19:41 to 20:13 and from 05:27 to 05:49 (`GLOW_KEYS`), as in every sky of the game; else a dark sky would light up for a moment.

### Light in real units, a low sun, and weathers that breathe (0.17.0)

`pack/look.py` draws each weather from its real numbers with a small sky renderer (light scattered in the air as Unreal's SkyAtmosphere does it, height fog, two lights, the limits of the game's exposure). It is a drawing and proves nothing, but it showed what was wrong with the recipes:

- **All light of the game is in real units.** By day the sun has 9,000 lux, by night 25, and the camera opens accordingly. Northern lights, the band of stars and glowing fog are as bright by day as by night, so beside a full sun nobody sees them. Gearbox's own magical skies (the prison at the beginning, the tower of the Timekeeper, the cove) have a sun of 17 to 400 lux by day, with northern lights of 8 where an ordinary night has 0.03 to 0.13 [data]. The recipes do the same now (`_day`).
- **Where the sun stands is a value like any other**: `_SunlightRotation`, degrees along its arc (6 in the morning, 90 at noon, 185 at sunset; 43 all night, when the same lamp is the moon), and `_SunlightZenithOffset`, how far the arc leans [data]. `sun_low` in a recipe lets it rise as always up to so many degrees, wait there until noon, cross the sky in seven minutes and wait on the other side; it sets and becomes the moon as in the base skies of the open world (`build_pack.low_sun`). In that moment the lamp jumps from 185 to 43 degrees. The open world makes it black meanwhile, most DLC maps do not, so every weather that says how bright the lamp is lets it go out from 5174 to 5186 s, and at dawn again (`LIGHT_KEYS`). Harmonica and the cove count the degrees from another turn; `whole_turns` adds the full circle, or the sun would run around the world. The clock and everything that hangs on it (events, the save, friends' time) know nothing of it. While such a weather arrives, the sun travels, and the shadows with it.
- **Light of 2,800 K colours the whole sky orange.** A nearly white sun near the horizon does it better: warm around it, blue above, as in nature.
- **A sun of 25 degrees would be a white hole**: its light is spread over the disc, and still a hundred times brighter than the sky. `_disc` works out how much of it the picture can take.
- **The second light in the sky stays on by day**, with a seventh of the sun. In another colour it paints the shade.
- **The fog in which light can be seen ends after 60 metres.** `fog_far` lets it reach 200 to 400. The grid of that fog keeps its number of cells, so it costs nothing more.
- **A weather breathes** (`Swing`): two keys for each swing of three minutes, because the game goes evenly from one key of a curve to the next [code: 140f3fd67 copies the whole curve of the new weather and only draws a straight line over the seconds in which it arrives; keys are added without a curve of their own]. All values of a weather share their keys. Nothing that lights the whole picture swings strongly: the hue of some skies wanders, fog glows more and less. In those 26 weathers (`catalog.GLIMMERS`) rewinding is slower than usual, so that the light never changes more than three times a second. With frozen time all of it stands. On the small DLC maps weathers breathe half as fast, for the sake of the size of the file.
- **What some regions never state** (light from below, colour of the sun's disc and of lit clouds, the edge of light around figures) is set back by the neutral weather that follows such a weather for 7 to 21 seconds, as for the colours of snow and the saturation before (`CARED`).

What is not certain: how bright the northern lights and stars really are beside these suns, how thick the fog is where the player stands (the height of its base is not known, so all fog that matters now hardly depends on it), and whether the travelling sun feels natural.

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

- **It sets the clock**: `SetTimeOfDay` in the fight on Elpis (twice, five seconds apart), and four story missions through the fact `TimeOfDay`. Such a jump draws a new weather, and its light comes a minute late like after every jump. The mod sees that the clock stands more than 20 seconds of the day away from where it can have gone to, and does the same as after a jump of its own: light, the wanted weather again, a moment of rest for the friends' light. Only the clock itself is not set again, or a weather that the script has set together with the time would be thrown out. After a cutscene, a photo or a while without a body the clock may have stood or gone on, so anything in between is no leap. At most every five seconds, so another mod that sets the clock all the time does not make both work without end. A time that a mission sets counts; only frozen time, a loop, the real clock and a part of the day that is left out go before it, and they take the clock back at most every five seconds, too: until 0.17.0 they did it ten times a second, and the sky flickered between two times. A wish of the player never waits for that. [sim]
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

## Is there a newer version?

The button "Check for updates" asks `https://api.github.com/repos/ZcarecroW/bl4-weather-time-ultra/releases?per_page=5`, once per click and at most once a minute after an answer. ("latest" would leave out every alpha.) Everything about it is in `updates.py`:

- It waits in a thread of its own, which touches nothing of the game: no object, no word of the window, no log. The game thread takes the answer over while the window is open. Measured with the real address: 0.4 to 0.7 seconds, 60 KB, and meanwhile no other thread was held up for more than 18 ms.
- https with the certificates of Windows, no redirects, 8 seconds for each step, at most 1 MB. After 20 seconds the window stops waiting, and a late answer belongs to nobody.
- Of the answer only `tag_name` of releases that are no draft is looked at, only in the form `v1.2.3` with an optional `-alpha` or `-beta`, and the text that the window shows is put together anew from the three numbers.
- "Open the download page" hands one fixed address to Windows (`os.startfile`), never one from the answer.

`tests/test_updates.py` plays it with a stand-in for GitHub: no connection, errors, rubbish, an answer that never comes, the mod taken out meanwhile. No test touches the real network, except by hand with `--really`.

## Settings of older versions

The SDK reads the settings file like this: an option it does not find keeps its default, so does a choice that does not exist any more, an option is only looked for in the group where it stands now, and a file with one wrong comma is thrown away as a whole. All of that without a word. [source: mods_base]

So `carry_over.py` reads the file first, once per start, in `OwnMod.load_settings`:

1. **Steps.** The file says how many changes of meaning it has behind it (`format`). Each step of `STEPS` that is missing is done, in order. The first one: "0 quiet minutes" became a switch of its own in 0.16.0.
2. **By name and kind.** Every option is found in whatever group it stands; numbers are brought inside their limits, words that mean a number or a yes are taken as such, choices are compared without regard to capitals.
3. **Damaged files.** Each name that the mod knows is looked for by itself, and the value behind it counts if it is complete. So one wrong comma costs one setting at most, and a list or a table is never half there.
4. **Files that are right, but that the SDK cannot read:** with the three bytes some editors put before the text, or with letters that are not ASCII. They are written anew.

Only if something had to be done, the file is replaced, in one step like every save. If that is not possible (read-only), the values count until the game ends. `tests/test_carry_over.py` starts with the settings of every version since 0.9.0 in which a player had changed everything, cuts a file off at every fifth character, damages 400 files at random, and tries files made to block the start (at most 200 KB are read).

The weather file has no settings, but it can be forgotten when the mod is updated. The mod knows the checksum of the one that belongs to it (`weather_file.py`, written by `pack/build_pack.py`), which stands in the first 48 bytes of every pak, and says so if another one lies there.

## What it costs

Performance and security come first with every change to this mod: each one is counted and compared with the budget before it goes in.

Each touch of the game through the SDK costs about a hundredth of a millisecond, each new part of a window about a tenth. So the mod does little and rarely: 20 short turns a second while you play (30 while the weather changes), a moving clock 10 times, a look whether the game is paused 4 times (only alone), a look at the ground 2 times (10 to 20 while the weather changes, 5 while snow or sand settles), a look at the world once a second. The key of the window is asked for 20 times a second, because on some PCs the key handling of the SDK fails; as soon as the SDK has reported that key once, 10 times are enough. What a region is and where it lies does not change, so it is asked for when it is loaded and then every 30 seconds. And as long as sky and ground stand still, nothing is worked out about them.

**The settings file is not written in the middle of play.** That takes 1 to 4 milliseconds, ten times longer than the longest turn of the mod. So the mod waits for a pause, a loading screen, or something you do yourself, and only without any of that it writes every ten minutes, for the case of a crash.

| Counted in the simulation (`tests/cost.py`) | per frame at 60 fps | longest frame |
|---|---|---|
| playing, until F2 was pressed for the first time | 0.007 to 0.012 ms | 0.15 ms |
| playing after that | 0.006 to 0.011 ms | 0.14 ms |
| window open (most on the page Stories: 33 tiles with a switch each) | 0.15 to 0.27 ms | 0.4 ms |
| the same on the largest page, all combinations in the lottery (270 fields) | 0.5 ms | 0.7 ms |
| window open, the mouse stays on a button | 0.13 to 0.15 ms | 0.3 ms |
| opening a page for the first time | up to 4.3 ms, for 5 to 25 frames | 4.3 ms |
| a click: touches of the game | | 0.2 ms |
| a click: describing the page anew, in Python (measured outside of the game) | | 0.6 to 1.3 ms, 2.4 ms on the largest page |

Beside that there is the mod's own Python code, about as much again: 0.5 to 0.7 ms in each second of play, a hundredth of a millisecond per frame (measured outside of the game, `tests/pace.py`). The prices per touch are other people's measurements, so these are estimates; `wtu` measures on your PC. `tests/test_cost.py` keeps the budgets. The graphics card has little extra to do: while the sky changes, the light of the world is made in one round after the other, as Unreal does it all the time by default, and afterwards only on demand again; the new weathers use the game's own fog, light and particles within the range of the game's own skies (a few let two or more things fall at once, as the game's blood rain does; together never more than there, a test adds it up), and the game limits by itself how often the shadows of a moving sun are drawn.

## What stays behind when the mod is gone

**In the save: nothing.** Clock, day counter, pause, weather and base skies are all marked `Transient` in the game's type data: they are never written. [data] The only thing about time in a save is the word above. The game writes it with or without a mod, only on the host's PC, and overwrites it when the next part of the day begins. The names of the new weathers appear nowhere in a save. The mod itself calls no function that saves, gives, counts or completes anything.

**On the disk: three files**, and the mod writes only the first one itself. (While saving, for a moment, a file `weather_time_ultra.new` lies beside it: it takes the old one's place in one step, so a crash cannot damage the settings.)

| File | What |
|---|---|
| `sdk_mods/settings/weather_time_ultra.json` | the settings, written by the SDK |
| `sdk_mods/weather_time_ultra.sdkmod` | the mod |
| `OakGame/Content/Paks/WeatherTimeUltra_999_P.pak` | the weather file, only if you put it there |

The lines in `unrealsdk.log` disappear with the next start: the SDK empties that file each time. [code: `logging.cpp`, `trunc`]

**A region that is not loaded when the mod goes.** For the game the base sky of a zone is a note under the zone's name, kept until the map is left; loading the zone again reads it, and only the zone itself can change it [code: 148606b52 writes it, 1486072dc is for guests only, entries are never removed]. Whoever loads a zone again that never had a sky of ours over it has nothing to do with this: such zones are left alone, also after a combination. So a zone that lies far away when the mod is switched off cannot be given back at that moment. The mod remembers the names of such zones (`World.lent`), and a tiny hook of its own (`aftercare`) looks once a second whether one of them is there again, gives it its own sky back, and ends itself after the last one or with the map. It runs only in this case, also after "Remove the mod", and does nothing else. [sim]

**When the game refuses a call in that moment.** The clock, a weather, a base sky, the ground: whatever could not be given back when the mod was switched off is tried again by the same small hook, once a second, until nothing is left (`Director.owes`, `Director.pay`). After ten errors it gives up, and with the next map everything is gone anyway. `tests/test_eighth_look.py` refuses single calls on purpose. [sim]

**REMOVE THE MOD** in the window does it in this order: weather and base skies back to the game; the clock to the time it would show if the mod had never been there, so that even the word in the save is the game's own (while the mod was switched off, what counts is how far the game's own clock has come: it stands in the menus); input free; settings file deleted, and nobody can write it again; mod file deleted; mod out of the SDK's list. The second click counts one second after the first at the earliest. Whoever has unpacked the mod into a folder is told to delete that folder. Only the weather file has to wait: the game holds it open while it runs, so the mod names it and you delete it afterwards. `tests/test_leaving.py` plays an evening with everything the mod can do and then compares every file of the game folder and the state of the sky with the time before. [sim]

## Security

- Network only in `updates.py`, only after a click, see "Is there a newer version?". No files except the SDK's own settings file, no other programs (the browser is opened by Windows, after a click), no third-party packages. The only files it can delete are the three named above, by their exact names, and only after two clicks.
- One direct memory write: the byte 0 or 1 of a reflected bool (`set_flag` in `game.py`), at the offset the running game reports. No fixed addresses, no code patches.
- Values from the settings file are checked for type and range before use, also the lottery's last draw. `tests/test_safety.py` fills all of them with rubbish and plays.
- What the mod may import and call is a fixed list in the same test (`importlib` only for the words of the language in use, from a fixed list of names). Every object of the game that is kept for longer than a frame is a weak pointer.
- [SECURITY.md](../SECURITY.md) says the same for players, and how to report something.
- As a guest the mod only reads which weather there is and where you stand, and lets snow and sand settle in your own picture. It asks the host's game for nothing and sends nothing.
- On a guest's PC the host decides what stands in some of the lists that the mod reads (which sky lies over which region). It looks at 64 entries at most, so nobody can keep your PC busy with an endless one.
