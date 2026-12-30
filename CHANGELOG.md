# Changelog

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
