# Changelog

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
