# Notes for working on this mod

- Layer of the weather file: `oak2.proto_352400`. Never change it: a renamed layer would stand beside an old file instead of replacing it.
- Names of the new weathers start with `WTU_` and are saved in settings and asked for over the network: never rename one, only add.
- `src/weather_time_ultra/` is the mod (folder name = package name). Only `game.py`, `window.py` and `canvas.py` touch game objects. Wrap what may fail in `helpers.attempt`: it logs once and shows up in `wtu`.
- `tests/session.py` holds the rules of the game's network and clock. If the live test shows something else, correct the rule there first, then the mod.
- Build: `python -I pack/build_pack.py --toolkit <toolkit>`, then `python -I tools/bl4.py sdk check` and `sdk pack src/weather_time_ultra --pak build/pack/WeatherTimeUltra_999_P.pak -o build/release` in the toolkit.
- After a game patch: rebuild the weather file, run the tests, `sdk check`, compare `docs/how-it-works.md` with the new build if anything about time or weather was in the patch notes.

## Decisions of the owner (interview of 2026-12-30)

- Only the host installs the mod. New weathers yes, but marked: "everyone sees it" or "with file".
- No control by friends (the game has no text chat).
- Many stories with own chances, none may feel scripted. All four moods. They may jump in time; a clock frozen by the player always wins.
- Quiet time between stories "balanced" by default, adjustable. World logic on by default, can be switched off. Dense weather stays dense.
- Control centre with tabs; messages only for own actions by default; continue after a restart by default. All of it adjustable.

## Open until the live test

Everything in `docs/live-test.md`. Weakest points: how the 22 new weathers look (numbers are safe, taste is not proven), whether the neutral layer is needed or enough, DLC maps with `bEnableWeather` off.
