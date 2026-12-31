# Changelog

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
