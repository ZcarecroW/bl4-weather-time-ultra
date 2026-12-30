# Changelog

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
