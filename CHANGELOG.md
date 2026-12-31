# Changelog

## 0.18.1-alpha (2026-12-31)

**A check of everything: cheaper, and more robust.** No new weathers and no new settings. If you have 0.18.0, replace only `weather_time_ultra.sdkmod`: the weather file is the same one. (From an older version: replace both.) Tested in the simulation only.

- **Performance.** Counted in the simulation, per frame at 60 fps:
  - Playing costs a third to a half of what it did (0.006 to 0.012 instead of 0.008 to 0.021 ms). The mod no longer asks the game who you are in every turn, gets up 20 instead of 30 times a second while the weather stands still, and does not work out the snow on the ground again as long as nothing changes. Its own Python code, now measured as well, takes about a quarter less time.
  - **No file is written in the middle of play any more.** While stories were on, the settings file was written every minute or two. That takes 1 to 4 ms, ten times longer than anything else the mod does. Now it waits for a pause, an open menu, a loading screen, or something you do yourself; without any of that it is written every ten minutes, for the case of a crash.
  - The open window costs up to 30 percent less: only the button below the mouse is asked at once whether it was clicked.
  - Where you stand is read once a second, not once for every region of the map.
- **Fixed, in everyday use:**
  - **A quick loop lost the sky.** When a weather came while a loop was on its way back, the clock went on backwards and the sky forward. At 60x the two were up to 20 minutes of the game's day apart, and it took ten minutes until they were together again. Now the loop rests until the weather is there.
  - **With friends the clock could hang at dusk and dawn**, for one and a half to six minutes, when day and night had different speeds and one of them was 1x. Each time the light of the world was made anew hundreds of times.
  - **Snow or sand could leap** when you came back after a death or a scene while it was melting.
  - **A double click could answer a question nobody had read**, even "From now on do it without asking". The buttons of a question now wait for 0.6 seconds.
  - A combination with a time of day of its own waits a few seconds before it moves the clock. Whatever you said about the clock meanwhile (a loop, "leave out the night") was overruled by it, and "Time stands still" named the wrong time. After switching the mod off and on, that old time could still come.
  - When the window was closed while you had no body, the game got its mouse back only by half.
  - Wet ground could dry visibly in one step when the sky turned just before the snow came.
- **Fixed, when the game refuses a call.** That should hardly ever happen, but until now one single refusal was enough:
  - a chosen weather never came, or one region kept the sky of a combination, until something else was chosen;
  - after switching the mod off, the clock could stand still for good, or a weather stay until the next map. Now the mod tries again once a second until everything is given back, and ends only then;
  - a click was lost, or the mod did not notice that a map was new.
  - To check this, each single call of the game was refused once in four whole plays, 925 times. Nothing stays behind any more; before, 4 in 100 of these plays went wrong.
- **Safer:** on a friend's PC the host decides what stands in some of the lists that the mod reads. It never looks at more than 64 entries now, so an endless list cannot keep your PC busy.
- Checked with a second reader who had not written the code, several hundred random plays, and a test for each of these points that notices when the fix is missing.

## 0.18.0-alpha (2026-12-31)

**Snow and sand settle on the ground instead of popping up.** Replace both files, the mod and the weather file. Tested in the simulation only; how it looks in the running game is the first thing to try ([docs/live-test.md](docs/live-test.md), rows G1 to G6).

- **What was wrong.** When a weather came that does not belong to the region, snow in the Fadefields for example, half of its cover was there from one picture to the next: on the ground, on roofs, even on walls, then it became thinner again, and only then it grew as it should. The game itself does that. The reason stands in its compiled shaders: every surface only knows "snow: yes or no", and how thickly it lies is a number that snow, sand and rain share. In the Fadefields rain always counts there with its full weight, although nobody sees it. Even weathers with a few glittering flakes had this flash.
- **What happens now.** The mod watches the numbers of the sky, hides the cover shortly before the "yes" and then lets it grow, in 45 seconds by default: first where the ground is flat and even, last on the slopes. Walls stay free, except in weathers in which rain and snow or sand fall together: there the game covers them, too. When the weather goes, it melts or blows away; such a change takes longer than you have set, up to twice the time or 40 seconds.
  - It works for every weather that brings snow, sand or ash: new ones, those of the game, combinations, stories, the lottery, and also for what the game does by itself.
  - In the mountains, natural snow is not hidden before more of it comes, and after another weather it comes back softly. The snow on far peaks stays where it is while it snows on your meadow; only where rain still counts at the moment of the "yes" it is gone for 10 to 25 seconds: with the game's own snow or dust in the Fadefields ("Snow", "Rust storm"), with rain and snow or sand at once ("Sleet"), and between a downpour and snow.
  - Wet ground dries softly when snow follows a downpour, and gets wet softly the other way round.
  - **Your choice:** page Settings, "Snow and sand settle", from 15 to 180 seconds, or "at once", as the game does it.
  - It costs next to nothing: two short looks a second, ten to twenty while the weather changes, five while something settles.
- **For friends.** With the new weather file alone, without the mod, the snow of the new weathers no longer flashes on a friend's PC either; it only settles more quickly there, and sand can still appear in patches. The game's own snow outside of its region, and rain together with snow, still come there as the game does it. If a friend has the mod as well, snow and sand settle on their PC as on yours, except when your clock leaps at the same time, as with "Snow in summer": there they come in one step. That is the only thing the mod does for a guest. Without both they see it as the game does it.
- **Four more abrupt changes are gone.** All of them could only be seen now and then, and are older than this version.
  - **The game's own weather could snap in.** The game draws one after every leap of the clock. If one of yours was still on its way then, the game's had to wait for it, but the mod had stopped looking after it by the time it came. With frozen time, a slow clock or a loop it was there from one moment to the next. Now the clock waits for that one as well, also when it comes between two of yours.
  - When several regions got their weather at the same moment, the mod only waited for the first of them. A story with a time lapse could start its clock while the sky of another region was still halfway: there the weather was suddenly complete. Now the clock waits for the slowest. The same goes for two weathers in a row right after a combination.
  - A combination with a time of day of its own, such as "Snow in summer", moved the clock right after it had asked for the weather. If the clock had to go back, the new weather only came when a timer of the game ran out, half a minute later and in one step. Now it comes together with the leap of the clock.
- **Fixed for friends:** when one friend left and another one joined within a second, the mod did not notice, and the new one saw no weather at all in place of a new one until the next change.
- The light of the world catches up within ten seconds, not up to seventy, when a weather took longer than the mod had expected. For that it asks for new light eight more times after a change of weather (up to 25 times during one), and never for anything else.
- `wtu` has a new line, "ground": what the sky says about sand, rain, snow and ash, and how much of it has settled.
- **Checked again:** performance (0.016 instead of 0.015 ms per frame in the simulation, the longest frame is about as long as before), security (nothing new is written to the disk, sent or kept; everything goes back at once when the mod is switched off or removed), and more than two thousand random plays with a referee that now watches the ground, too. They found three of the four abrupt changes above and a dozen small faults in what is new here, all of them corrected.

## 0.17.1-alpha (2026-12-31)

**A check of everything: cheaper, more robust, safer.** No new weathers and no new settings. If you have 0.17.0, replace only `weather_time_ultra.sdkmod`: the weather file is the same one. (From an older version: replace both.)

- **Performance.** Counted in the simulation, per frame at 60 fps:
  - Playing costs half as much as before as soon as you have opened the window once with its key (0.007 to 0.012 instead of 0.017 to 0.022 ms), and the longest frame is half as long or less (0.09 to 0.17 instead of 0.26 to 0.31 ms). The mod no longer asks for its key 30 times a second when the SDK has already shown that its keys work, and it no longer measures every region of the world anew each second. In places with many regions that saves the most.
  - The open window costs up to 60 percent less while the mouse stays on a button and you read (0.14 to 0.16 ms). Clicks are noticed as quickly as before.
  - After a combination, or a new weather with "Similar sky for friends", each region that the world loaded later got its own sky once more, until the next map, and each time the light of the whole world was made anew: 166 instead of 9 times in ten simulated minutes. Now only regions that need it are told.
  - No more ten looks a second at the world while one weather waits for another, and the largest pages of the lottery cost a third less.
  - The settings file is written once a minute at most, not twice.
- **Fixed:**
  - **A weather could stay away for the rest of the session.** When a boss fight or a mission held its own weather against yours for more than a few seconds, the mod gave yours up for good, until it was switched off and on or the game was started again. Now it tries again on the next map, and after ten minutes at the latest. A cutscene does not count as a refusal at all.
  - **The sky could flicker.** With frozen time, a loop, the real clock or a part of the day left out, and another mod or a script that held the clock somewhere else, both took turns ten times a second. Now the mod takes the clock back every five seconds at most.
  - **A double click on "Remove the mod" removed it at once**, settings included. The second click now counts after one second at the earliest.
  - A time that was asked for in a pause or a cutscene could still come after "Everything back to normal", or after switching the mod off and on.
  - Taking the mod out sets the clock to where it would stand without it. That was wrong when the mod had been switched off for a while and the game had stood in its menus, or when you had been without a body for long.
  - With a region chosen, the page Weather lit the tiles of all regions. The minutes on the page Stories stood still. An unpacked mod was called "gone completely" although its folder stays; now the folder is named.
  - Friends hear at once of a region that loads under a combination. And when you took a photo while a story moved the clock, a friend's world could keep the light of the photo for a minute; now it is right after three seconds.
- **Safer:**
  - An error whose text changes each time (an address, a number) can no longer fill the log: five different ones per part of the mod, then it is quiet.
  - Names of keys in the settings file are checked before the game hears them. A damaged or manipulated name gets the default key back.
  - Switching the mod off reaches its end whatever fails on the way: time and sky go back even if the settings cannot be saved or the game refuses an answer.
  - The lines of the mod in the log, those of `wtu` too, name files from the game folder on. So you can post them without showing where your game lies.

## 0.17.0-alpha (2026-12-31)

**The new weathers got a sun, depth and movement, and your settings survive every update by themselves.** Replace both files, the mod and the weather file. Tested in the simulation only: nobody has seen the new skies in the running game yet.

- **All 130 new weathers reworked from the ground up**, this time with a drawing of each one from its real numbers. It showed what the numbers alone had hidden: by day many looked like the same blue sky with a tint, an "eclipse" was a bright noon, and northern lights could not be seen beside a full sun.
  - **The sun stands where you can see it.** In 120 weathers it stays low above the horizon all day, with long shadows, a glow around it and blue above. The clock stays where it is; the sun travels there while the weather arrives, and back when it goes. "Giant sun", "Red giant" and "Vaporwave" have a huge disc behind the mountains.
  - **Magical skies work by day as well.** Aurora, Ocean of stars, Blood moon and others turn the sun down as Gearbox does on its own magical maps; the camera makes up for it, and what shines in the sky shines.
  - **Two colours instead of one:** the light in the shade has its own, mostly the opposite one. Figures and enemies get a matching edge of light.
  - **Rays of light reach between hills**, not only between trees. More of the game's own cloud types, among them those of the blood rain and of the crater.
- **Weathers breathe.** In 79 of them, and in seven that stand in for the game's own on DLC maps, something never stands still: rain, snow and dust come in gusts, northern lights rise and sink, glowing fog swells, "Oil film rainbow" and "Pearl sky" wander between two colours. Slowly, in three minutes from low to low. With frozen time they stand still, too; and where the light itself rises and sinks, rewinding goes a little slower, so that nothing flickers.
- **36 stories told anew**, the thinnest ones: more chapters, a beginning, a climax and an end, with the new skies.
- **Settings of older versions carry over by themselves.** Once per start, before anything else, the mod looks at your settings file. Whatever a new version calls or counts differently is converted, and what does not fit any more is brought to the nearest possible value. Files damaged by a crash or by a slip while editing are rescued as far as they can be read; before, one wrong comma, or an editor that marks its files, set everything back to the beginning. You do not have to do anything, and there is no second file.
- **Fixed on the way:** "0 minutes between stories" from versions up to 0.15 had silently become 1 minute with quiet stretches. Now it means what it did: no quiet stretches.
- **No more leftovers.** Whoever chose "Noir" and a few seconds later rain could keep the black and white under the rain, sometimes until the next new weather. Now the neutral weather in between is waited for. A combination with a time of day of its own brings that time when its sky is there, not before.
- **Softer endings.** When a new weather gives way to one of the game, its colours are now taken back in 12 to 20 seconds instead of 6, and no change in a story is quicker than 8 seconds.
- **Forgot the weather file?** If it is of another version than the mod, a short message says so at the start, and the page Settings, too.
- **Performance and security**, checked with every change: playing costs the same as before. The weather file has 5.3 instead of 2.0 MB because of the movement, a twentieth of the game's own tables; it still only adds and changes nothing of the game. No new permissions, files or connections.

## 0.16.0-alpha (2026-12-31)

**The quiet hours have become worth a look**, all new weathers were made better, and friends without the weather file see more of what you see. Replace both files, the mod and the weather file. Tested in the simulation only: whether the new skies are as beautiful as their numbers promise, only the game can tell.

- **Quiet stretches, on or off.** On the page Stories there is a new switch "Quiet stretches" (from the start: on). On: between two stories and after a storm the sky rests, but it no longer goes back to the game's ordinary weather. Slow, gentle and unusual skies follow each other instead, whatever suits the place, the hour and the kinds of stories you have on. Off: no rest. One story follows the other, a storm may follow a storm, and calm chapters become bolder.
- **36 new weathers, made only for these hours:** Giant sun, Watercolour, Honey light, Dandelion clocks, Forest light, Ceiling of clouds, Diamond dust, Moon halo, Glow-worms, River of stars, Ghost lights, Black pearl, Sea of light, Glowing plankton and more. They have a group of their own on the page Weather, "Quiet skies", and a mix in the lottery, "Quiet hours".
- **All 94 older new weathers reworked** with 18 more of the values that Gearbox's own skies use: a glow around the sun, its size, the height of the clouds, a second layer of fog, ozone, the height of the air, shining fog at night. An eclipse, an aurora or a storm of dust now differ in more than their colour.
- **Stories:** 231 chapters show a more fitting sky. While stories rule, no weather looks like an ordinary day any more, and one that would become ordinary, because the sun goes down or you walk into another region, is replaced.
- **Friends without the weather file see something closer to your sky.** For every new weather and every region the closest weather of the game was found by comparing the numbers of all of them, by day and by night, and where it helps they also get the sky of another region below it. You notice little of it, because your new weather covers it. Switch: Settings, "Similar sky for friends".
- **A trial, off from the start: "Colour veil for friends".** Lays the colour of the new weather very faintly over the picture of your friends. Only for sessions in which nobody but you has the weather file.
- **Check for updates.** A button on the page Settings asks GitHub whether there is a newer version, only when you press it. Nothing is downloaded or installed; a second button opens the download page in your browser.
- **The window shows colours.** Point at a weather, and below the explanation stand its colours at noon and at night, and whether it is seen best by day or by night. "Surprise me" no longer picks an ordinary weather, or one that cannot be seen at this hour.
- **Fixed:**
  - with a friend in the session the host saw the game's own weather for a moment between two new ones;
  - a click on a page was lost while the page before it was still being built;
  - whoever switched the mod off or removed it far away from a region could find that region under a foreign sky later, if a combination had been on. Now it gets its own sky back as soon as the game loads it, also when the mod is gone already;
  - with the lottery on and 0 minutes of quiet time the lottery never drew. The shortest quiet time is now one minute on average; for none at all there is the switch;
  - a friend who joined in the very moment in which the mod was switched on with frozen time kept a wrongly lit world.
- **Performance and security**, checked with every change: playing costs the same as before (counted: 0.02 ms per frame). The weather file has 2.0 instead of 1.1 MB, it still only adds and changes nothing of the game. The question to GitHub runs beside the game, so nothing waits for it; what comes back is reduced to three numbers. `wtu` now also says what friends without the file see.

## 0.15.0-alpha (2026-12-31)

**Every story has a switch of its own**, and the mod now knows every sky of the game: all scripts and all 23,502 levels were read for what they do with weather and time. Tested in the simulation only.

- **Switch single stories on and off.** On the page Stories each tile has a small field: bright, it may begin by itself; dark, it never does. "All on" and "All off" for each kind, so three favourites are picked in four clicks. The switch of the kind says how many of its stories are on, and keeps your choice when you switch it off and on. A click on a name still tells any story.
- **With few stories on:** a single story comes again and again (before, one that was told last was always left out). If none fits the time of day or the place, the next one waits until one does, instead of for a whole quiet time, and the window says so. "Tell one now" only takes stories that are on.
- **Bounty Pack 5, "Amara and the Vile Shadows":** the mod did nothing on this map. With the weather file it has weather now.
- **Halls and vaults stay dry.** It snowed inside the houses on the map of Mercenary Day and in the Vault of the Damned. As long as the world logic is on, rooms keep their own light, and no story begins while you stand in one.
- **Boss fights and missions that change the sky:**
  - when the game itself sets the clock, the world gets the right light and your weather is back at once, not after a minute or some seconds;
  - in the second phase of the fight in the volcano your weather disappeared, and one chosen there was given up for the rest of the session;
  - a friend without the weather file could keep the weather that the game had drawn, while you saw yours;
  - "Remove the mod" puts the clock where it would stand without the mod, and now that includes times that missions have set.
- **No story begins where nobody can see it**, for example in the tower of the Timekeeper, or on maps without weather when the weather file is missing. The page Stories says why.
- On DLC maps the window showed names such as "V_Snow_Medium" when the world logic turned one weather into another. Now it says "Snow".
- **New weathers are complete everywhere.** On Harmonica, on the map of Bounty Pack 4 ("Murders and Acquisitions") and in the city some lacked their aurora, stars, dust or snow. This needs the new weather file; on all other maps it draws exactly what the old one did.
- **Light for friends:** right after somebody has joined, a jump from day to night left his world bright for up to a minute if a weather was on its way. And with frozen time it stayed wrong for good after a photo that was taken while a weather arrived.
- **Performance and security**, checked with every change: playing costs the same as before (counted: 0.02 ms per frame), the page Stories 0.4 instead of 0.3 ms while it is open. No new permissions, files or connections. The one new thing in the settings file, the list of stories that are off, is checked before use.

## 0.14.0-alpha (2026-12-30)

**Weathers come softly, and stories take their time.** Everything has to work together: this version was checked for what happens **between** the parts. Found by the owner while playing, by reading the mod and the game's code again, by two independent readers, and by a referee who compares after thousands of random plays what the mod promises with what everybody sees. The repairs were tested in the simulation only. The weather file is the same as in 0.13.0.

- **No more cuts.** Every now and then a weather came at once instead of fading in, most of all in stories. The game ties the change to its clock: whenever a story, frozen time, own speed or a loop did something with the clock, the change was cut off. Now the weather arrives first, and the clock goes on with its own thing afterwards. With frozen time the sun leans forward a little meanwhile and comes back; a fast clock takes it slowly for that moment. Friends see the same.
- **Stories have a calmer rhythm.** A weather used to be fully there for about 72 seconds, often less. Now it stays about three minutes, counted from the moment it has arrived. Fewer small detours, rare skies stay longer, within a chapter only the strength changes, and after a storm there is always a calm weather. A story takes about 15 to 25 minutes.
- **New scale "A weather stays for"** on the page Stories, from half a minute to 15 minutes, and a switch "Rhythm follows my clock" for those who want it to go with "Own speed".
- **The game's menus.** Alone, the game stands still in backpack, map and pause menu, but the mod went on: the sun raced on behind the menu, stories and "Keep my weather" ran out unseen, and a weather that was drawn meanwhile could be given up for the rest of the evening. Now everything waits until you are back.
- **Photo mode.** With frozen time, a loop or the real clock the mod took the photo mode's own time slider away again within a moment. Now it lets go of the clock while you take photos, and neither a story nor the lottery changes the sky.
- **The light of the world**, again:
  - whoever made it night and opened a menu at once, or whose game stuttered, kept a bright world;
  - a click on the time bar with frozen time left a friend's world lit as before;
  - the first jump of each session and of each map ("The day goes on") gave friends no light at all;
  - a friend who joined shortly before time was frozen, or during a slow loop such as "Endless sunset", kept the light of another time of day;
  - "Freeze time" alone, or "Own speed" 0, kept light that was up to half an hour of the game's day old. Now it is renewed once more;
  - the weather that the game itself draws after a jump arrives slowly; the light now follows until it is there.
- **Wishes during a cutscene** build on each other: night, then "Freeze time" freezes the night. The sun that you pull meanwhile counts too, and what you ask for goes before "The day goes on".
- **Favourites:** "Keep the current one" really keeps the weather you see, also from a story, from a region of its own or from the game.
- **The lottery goes on after a restart** where it was. A playlist no longer begins with its first weather.
- **Colours:** after weathers that colour the world (Noir, for example) a second wish within seven seconds left some of it behind, and so did switching the mod off.
- A region that was not loaded when you let go of a weather kept it for good. It is given back when you come there again. The same when the mod is switched off while you have no body.
- The window follows the keys: a setting changed by a key or by pulling the sun is shown at once, and with the questions switched off a message says what gave way.
- "Remove the mod", pressed once, is forgotten when the window closes.
- A combination with a time of day also sets the clock while a loop runs that comes past that time.
- "Who decides" no longer names a story for the time after its part with the clock is over.
- The quiet time between stories counts from the moment you switch stories on or change it.
- The language chosen in the SDK's menu counts at once. A guest who presses a key of the mod is told why nothing happens. A message can no longer stay on the screen when the mod is switched off.
- **Performance and security** were checked with every single change: playing still costs about 0.02 ms per frame (counted, now for solo play as well), a paused game even less; no new permissions, files or connections, and the one new thing in the settings file, the lottery's last draw, is checked before use like everything else.

## 0.13.0-alpha (2026-12-30)

The first version after the mod was tried in the running game. What is new here was tested in the simulation only.

- **Fixed: the world stays bright when it suddenly becomes night.** The sky changed, the light in the world did not. The game renews that light only every 15 minutes of its day, and then with the sky of the round before; after a jump it came minutes late, with frozen time never. Now sky and world change together, also while you pull the sun along the bar and when a storm comes up. After a jump friends without the mod get the right light too, whatever the clock does next, and so does a friend who joins a frozen night. How it works stands in docs/how-it-works.md.
- **In all 14 languages of the game**, by itself in the one your game runs in, with the game's own names for regions and things.
- **The window is new and explains itself.** A column on the right says what each button does, who sees it and what else would change. A start page has the most important things and shows who decides about sky and clock right now. It uses the font of the game.
- **It asks before something else gives way.** Night while "Leave out the night" is on, a weather while the lottery runs, a story that moves the sun while time is frozen: the window shows what would change, and you decide. What only waits is shown with a button that ends the waiting. Can be switched off.
- **Three times as much:** 174 weathers (58 before), 123 stories (41), 18 times of day and 9 ready-made loops (9), and 12 ready-made mixes for the lottery. The new ones need the new weather file.
- When you set the clock during a story, the story goes on but no longer moves the sun.
- "Keep my weather" counts for the weather that is there already.
- Fixed: after a combination the weather stayed in some regions when the game should decide again.
- Fixed: weathers of single regions could come back after a restart although the lottery had taken over long ago.
- Everything was read once more by a second pair of eyes, which found 26 more mistakes, all repaired. Those you might have met:
  - rewind and forward could stick when another key was tapped meanwhile, and time raced on until the window was closed;
  - "Everything back to normal" and then a crash or Alt+F4: the old weather was back at the next start;
  - a weather for one region did nothing, or hit the whole world, while a combination was on;
  - "Leave out the night" threw a story that leads into the night back to the morning. Now it asks, and stories that begin by themselves leave the clock alone;
  - pulling the sun, rewind and forward ask too when the clock would not stay where you let go;
  - a cutscene swallowed "The day goes on" and any time you had asked for;
  - with a combination on and the mod switched off, the weather of the combination stayed;
  - "Continue after a restart" off also switched stories and "The day goes on" off;
  - a settings file edited by hand, or one that cannot be written, no longer stops anything.
- Less work: the way back of a loop makes new light once per second of the game's day instead of ten times a second, on every PC.
- `pack/verify.py` also notices what lies beside the mod in the zip.
- The SDK's mod menu only holds language, messages and a few switches now; everything else is in the window (F2), where it can be explained. Your settings are kept.

## 0.12.0-alpha (2026-12-30)

Performance and security. Counted and tested in the simulation, not yet in the running game.

- **The window no longer stutters.** A click rebuilt the whole window, up to 719 parts in one frame; now the parts stay and only what changed is told to the game. A tab is built over several frames and kept for the next visit.
- An open window asks the game three to five times less often per second, a closed one a third less.
- The tiles follow by themselves when a story begins, the lottery draws or you walk into another region.
- **A frozen sun really stands.** It used to be moved by a hair five times a second to keep the weather fading; now the sky is drawn without moving it. For guests the number changes by less than the game notices.
- Fixed: a jump of the clock could touch a weather region that the game had unloaded a moment before while you were travelling. In the real game that can end in a crash.
- Settings are saved in one piece: a crash while saving no longer loses them or leaves the mod switched off.
- `SECURITY.md`: what the mod can do, checked by tests in every version; `pack/verify.py` compares a download with the source.
- `wtu` shows the cost as milliseconds of each second and the longest frame.

## 0.11.0-alpha (2026-12-30)

- **Leaves nothing behind.** SETTINGS, REMOVE THE MOD: sky, clock and input go back, the settings and the mod are deleted. The clock goes to where it would stand if the mod had never been there. Only the weather file has to be deleted by hand, because the game holds it open. There is nothing of the mod in a save; what exactly is written where stands in docs/how-it-works.md.
- **The day goes on** where it stood, after a restart and on the next map. The game itself begins the morning, day, evening or night anew each time, so short sessions never saw a night ("perpetual daytime" in the Steam forum). Can be switched off.
- The lottery can be a playlist: weathers one after another, in your order; two tickets = twice as long.
- Two new weathers against the most frequent complaints about this sky: Crystal air (no grey fog, far view) and Bright night (a night in which you can see). They need the new weather file.
- `wtu` also says what the mod costs per frame and which files belong to it.
- A clock that the game itself has stopped is never started by the mod.

## 0.10.0-alpha (2026-12-30)

Learned from taking apart about twenty published mods and from what their users complain about. Still without the running game.

- Window: no click is lost while the game stutters; works without hover detection; closes only after the key was let go, so Escape no longer opens the pause menu behind it; keeps its shape on wide screens; gets the mouse back after switching to another program; if one step of closing fails, the player still gets all other input back.
- Arrow keys and controller: the window never takes the keyboard away from the game, because Unreal keeps the arrow keys and the D-pad for itself otherwise. The sun can be pulled along the time bar.
- F2 instead of F7, which seven other mods use. The key works even if the SDK's own key handling fails.
- On from the first start, with a short message that names the key.
- Console command `wtu`: what the mod sees, which other mods use the same keys, what went wrong.
- A part that fails no longer stops the others: a broken weather leaves the clock standing.
- The prologue has weather too.

## 0.9.0 (2026-12-30)

First version, for the first live test. Built and tested without the running game.

- Time for the whole session: freeze, choose, rewind, fast forward, own speed for day and night, real clock, loop, leave out night or day.
- 56 weathers: 16 vanilla, 4 from DLC maps, 14 combinations of base skies, 22 brand-new ones in an optional file.
- 41 weather stories in four moods, a weather lottery, world logic per region.
- Window (F7) in English and German, all settings also in the SDK's mod menu.
