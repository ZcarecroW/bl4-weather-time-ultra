# Notes for working on this mod

- Layer of the weather file: `oak2.proto_352400`. Never change it: a renamed layer would stand beside an old file instead of replacing it.
- Names of the new weathers start with `WTU_` and are saved in settings and asked for over the network: never rename one, only add.
- `src/weather_time_ultra/` is the mod (folder name = package name). Only `game.py`, `window.py` and `canvas.py` touch game objects. Who does what: `director.py` decides about sky and clock, `rules.py` knows what excludes what, `window.py` is input and bricks, `pages.py` what stands on the pages, `letters.py` how wide a text is, `words/` the languages, `presets.py` loops and mixes, `book_*.py` the stories. Wrap what may fail in `helpers.attempt`: it logs once and shows up in `wtu`.
- **Performance and security are always the top priority** (owner, 2026-12-30), before features and looks, with every change: count it (`tests/cost.py`), look at what is new in imports, files, input and kept objects (`tests/test_safety.py`), then commit.
- Performance: only tell the game what changed, and do nothing in most frames. `python -I tests/cost.py -v` shows who asks how often; budgets stand in `tests/test_cost.py`. The window describes itself anew after each change (`Window._draw` makes a list of `Part`s), `canvas.Stage` finds the differences.
- Security: what the mod may import and call is the list in `tests/test_safety.py`. Whoever adds to it gives the reason in `docs/how-it-works.md` and `SECURITY.md`. Objects of the game that are kept: `WeakPointer`, also in dicts.
- `tests/test_truth.py` is a referee: random plays with pauses, photo mode, cutscenes, travel, friends, off and on; then it compares sky, clock, light, friends and the start page with what the texts promise. After every change of director, clock, keeper or world run some hundred new plays: `python -I tests/test_truth.py 9000 100`. A complaint is either a mistake or a rule the referee does not know yet: find out which.
- `tests/session.py` holds the rules of the game's network and clock. If the live test shows something else, correct the rule there first, then the mod.
- **Before each release** (owner, 2026-12-30): check the mod for bugs, performance and security, best with a reader who has not written the code (that found more than all tests before: `tests/test_second_look.py`), and write everything new that was learned into the BL4 modding skills (their repository is private).
- Release: raise the number in `pyproject.toml` (numbers and dots only, else the SDK does not load the mod; with its download link), and the name `x.y.z-alpha` in `README.md` (both languages) and `CHANGELOG.md`; a test compares them. Every release gets a new number, so a report says which one it was. Commit and push to `main`, then `python -I pack/release.py --toolkit <toolkit> --publish`. Without `--publish` it only builds `build/release/`.
- Releases are **locked** since 2026-12-30 ("immutable releases" in the settings of the repository, switched on at the wish of the owner): after publishing, files and tag can never be changed. A mistake means a new number. The script fills a draft and publishes it at the end, as the lock needs it. Versions up to 0.12.0 are not locked.
- **Every release is an alpha (`x.y.z-alpha`, a pre-release on GitHub) until the owner has tried the mod in the running game** (2026-12-30). Each one carries the `.sdkmod`, a zip in game layout with the weather file, the pak alone and checksums.
- **The site** (https://zcarecrow.github.io/bl4-weather-time-ultra/, English and German) lies in `site/`: Astro with Starlight, only for building, nothing of it is in the mod. A push to `main` that touches it, or the words and weathers of the mod, publishes it (`.github/workflows/pages.yml`), and so does `pack/release.py`. Weathers, stories, times and mixes come from the mod's own files, download links and checksums from the newest release; the numbers in the texts are compared by `site/tests`. A change of the window or its words needs new pictures: `site/scripts/pictures.py`. Try it: `cd site`, `pnpm install`, `pnpm build`, `pnpm preview`. After every change `pnpm test` and `pnpm test:browser` (real browser, nothing is published without it): whatever can be clicked or typed into has a test in `tests/browser/play.spec.ts`.
- The site draws its skies from the recipes. They are drawings and say so; never call them screenshots.
- After a game patch: rebuild the weather file, run the tests, `sdk check`, compare `docs/how-it-works.md` with the new build if anything about time or weather was in the patch notes.

- **Texts:** `words/en.py` is the original, all other files have the same keys in the same order (a test compares them). A new text goes into all 14 files. Every button needs an explanation (`_about`), a test opens every page in every language and measures.
- **A new setting that can get in the way of another one** gets its rule in `rules.py`, never a silent change: `tests/test_rules.py` tries random wishes in random states, and complains when something changes that was not announced, or when a wish has no effect. Values that never go together are not offered at all.
- **A weather is a curve over the time of day** (`docs/how-it-works.md`, "A weather comes softly"): whoever moves the clock or asks for a weather goes through `World._comes` and `_lean`, or it comes with a cut. `tests/test_soft.py`.
- **Rhythm of stories** (owner, 2026-12-30, after a test in the game): a weather stays about 3 minutes, counted from the moment it is fully there, scale 0.5 to 15; stories 15 to 25 minutes, fewer weathers; independent of the clock, with a switch; rare skies stay longer; within a chapter only the strength changes; after a storm always a calm weather. "Madness" is not quicker than the others.
- **Which stories may begin** is `settings.told_stories()`: its kind is on, and its name is not in `stories_off`. Only names that are OFF are saved, so stories of a later version are on. Nobody is ever told a story he has switched off, unless he clicks it.
- **Every level of the game and its sky** is listed in `tests/test_logic.py` (`LEVELS`), read out of the game on 2026-12-31. After a patch with a new map: read them again (BL4 modding skills, `bl4m-data` world.md 1), add the sky to `catalog.SKIES` and `build_pack.CYCLES`, and look whether it is a room (`catalog.HALLS`: no forecast, walls around it).
- **The game sets the clock and swaps base skies too** (`World._leapt`, `World._look_for_swaps`). The referee knows both ("mission", "boss"). Whatever the game has done itself is never done once more, only completed.
- **What a player reads is never the name of a layer** (`Director.shown_name`); who sees a weather is decided by the layer at this place, not by the look (`Pages._stripe`).
- **Whoever changes the sky** must tell the light (`World._sky_changes`), or the world stays lit as before. `tests/test_light.py`.

## Decisions of the owner (interview of 2026-12-30)

- Only the host installs the mod. New weathers yes, but marked: "everyone sees it" or "with file".
- No control by friends (the game has no text chat).
- Many stories with own chances, none may feel scripted. All four moods. They may jump in time; a clock frozen by the player always wins.
- Quiet time between stories "balanced" by default, adjustable. World logic on by default, can be switched off. Dense weather stays dense.
- Control centre with tabs; messages only for own actions by default; continue after a restart by default. All of it adjustable.

- Every single story can be switched on and off, not only the four kinds (2026-12-31).
- After the first test in the game (2026-12-30, version 0.12.0: "everything seems to work"): all languages of the game, by default the one the game runs in; everything explained in the window itself, nobody should need a manual; settings that exclude each other are shown and the player decides; three times as many weathers and stories.

- **The mod leaves nothing behind** (very important to the owner, 2026-12-30): no file besides the settings file, nothing in the save, everything given back when it goes. Every new feature is checked for that first and added to `tests/test_leaving.py`; the facts stand in `docs/how-it-works.md`.

## Open until the live test

Everything in `docs/live-test.md`. Weakest points: the light after a jump (read in the code, not seen), how the 94 new weathers look (numbers are safe, taste is not proven), the game's font in the window, DLC maps with `bEnableWeather` off. The translations were made by AI and read by nobody who grew up with the language, except German.
