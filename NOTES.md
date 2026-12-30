# Notes for working on this mod

- Layer of the weather file: `oak2.proto_352400`. Never change it: a renamed layer would stand beside an old file instead of replacing it.
- Names of the new weathers start with `WTU_` and are saved in settings and asked for over the network: never rename one, only add.
- `src/weather_time_ultra/` is the mod (folder name = package name). Only `game.py`, `window.py` and `canvas.py` touch game objects. Wrap what may fail in `helpers.attempt`: it logs once and shows up in `wtu`.
- Performance: only tell the game what changed, and do nothing in most frames. `python -I tests/cost.py -v` shows who asks how often; budgets stand in `tests/test_cost.py`. The window describes itself anew after each change (`Window._draw` makes a list of `Part`s), `canvas.Stage` finds the differences.
- Security: what the mod may import and call is the list in `tests/test_safety.py`. Whoever adds to it gives the reason in `docs/how-it-works.md` and `SECURITY.md`. Objects of the game that are kept: `WeakPointer`, also in dicts.
- `tests/session.py` holds the rules of the game's network and clock. If the live test shows something else, correct the rule there first, then the mod.
- Release: raise the number in `pyproject.toml` (numbers and dots only, else the SDK does not load the mod; with its download link), and the name `x.y.z-alpha` in `README.md` (both languages) and `CHANGELOG.md`; a test compares them. Every release gets a new number, so a report says which one it was. Commit and push to `main`, then `python -I pack/release.py --toolkit <toolkit> --publish`. Without `--publish` it only builds `build/release/`.
- Releases are **locked** since 2026-12-30 ("immutable releases" in the settings of the repository, switched on at the wish of the owner): after publishing, files and tag can never be changed. A mistake means a new number. The script fills a draft and publishes it at the end, as the lock needs it. Versions up to 0.12.0 are not locked.
- **Every release is an alpha (`x.y.z-alpha`, a pre-release on GitHub) until the owner has tried the mod in the running game** (2026-12-30). Each one carries the `.sdkmod`, a zip in game layout with the weather file, the pak alone and checksums.
- After a game patch: rebuild the weather file, run the tests, `sdk check`, compare `docs/how-it-works.md` with the new build if anything about time or weather was in the patch notes.

## Decisions of the owner (interview of 2026-12-30)

- Only the host installs the mod. New weathers yes, but marked: "everyone sees it" or "with file".
- No control by friends (the game has no text chat).
- Many stories with own chances, none may feel scripted. All four moods. They may jump in time; a clock frozen by the player always wins.
- Quiet time between stories "balanced" by default, adjustable. World logic on by default, can be switched off. Dense weather stays dense.
- Control centre with tabs; messages only for own actions by default; continue after a restart by default. All of it adjustable.

- **The mod leaves nothing behind** (very important to the owner, 2026-12-30): no file besides the settings file, nothing in the save, everything given back when it goes. Every new feature is checked for that first and added to `tests/test_leaving.py`; the facts stand in `docs/how-it-works.md`.

## Open until the live test

Everything in `docs/live-test.md`. Weakest points: how the 24 new weathers look (numbers are safe, taste is not proven), whether the neutral layer is needed or enough, DLC maps with `bEnableWeather` off.
