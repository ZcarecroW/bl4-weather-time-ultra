# Security

**Found something?** Please report it privately: [Security, Report a vulnerability](https://github.com/ZcarecroW/bl4-weather-time-ultra/security/advisories/new). Only the newest version is looked after.

## What this mod is able to do

A mod for the Python SDK is a program with your rights; the SDK has no sandbox. So this is what the code uses, and `tests/test_safety.py` checks it in the source of every version:

- **Network: one question, and only when you ask it.** The button "Check for updates" on the page Settings asks `api.github.com` for the list of releases of this project, over https with the certificates of Windows. Nothing happens without the click. GitHub sees the address of your connection, as every web page does, and the name of the mod; nothing about you, your PC or your game is sent. Of the answer only a version number is taken, three small whole numbers; no text of it reaches the screen, nothing is downloaded, kept or run. An answer that is late, too long or nonsense counts as no answer. All of it stands in one file, `updates.py`, and no other file may use the network.
- **Other programs: none**, with one exception: "Open the download page" opens the page with the releases in your browser. It is always the same address, which stands in the source.
- **No code made from data**, no packages of others, no native code. The words of your language are a file of the mod itself, chosen from a fixed list.
- **Files:** it writes `sdk_mods/settings/weather_time_ultra.json` (for a moment under the name `.new` beside it, so that a crash cannot damage it; at the start it is read first and, if it comes from an older version or is damaged, converted: only known names, values inside their limits, at most 200 KB) and deletes only its own files, by their exact names, after you pressed "Remove the mod" twice.
- **Memory:** one single direct write, a 0 or 1 into a switch of the game's weather, at the place the running game itself reports.
- **Co-op:** it takes nothing from other players. As host it looks once a second whether somebody has joined: it compares the entries of the game's list, reads no names or ids from them, and keeps nothing. As a guest it only reads which weather there is, and lets snow and sand settle softly in your own picture; the host and the others notice nothing of it. Of lists that the host's game sends it never looks at more than 64 entries. The trial "Colour veil for friends", which is off unless the host switches it on, lays a faint colour over the picture of the friends in the session, at most 16 percent, with an ordinary function of the game; it ends with the switch, the map or the mod.
- **The look of the ground:** for snow and sand it changes four values that the materials of the running map share, with an ordinary function of the game. No sky, script or scene of the game writes these four. They are copies that belong to the map: nothing is saved, the next map has the game's own, and switching the mod off puts them back at once. If they are not as the game ships them, the mod leaves them alone.
- **Settings:** every number is checked for type and range before the game gets it.

## Is my download the real one?

Only from the [releases](https://github.com/ZcarecroW/bl4-weather-time-ultra/releases) of this project. Each has a `SHA256SUMS.txt`. To compare a download with the source, file by file: `python -I pack/verify.py weather_time_ultra.sdkmod`. (For the zips of 0.17.0 and 0.17.1 take this script from `main`: the one of those versions wrongly calls the grown weather file "too big".) It takes the zip as well, and complains about everything in it that is neither the mod nor the weather file. An `.exe`, a password or a "setup" never belongs to this mod.

Releases after 0.12.0 are locked: once published, nobody can change their files, and GitHub signs what was in them. With the [GitHub CLI](https://cli.github.com/): `gh release verify-asset TAG weather_time_ultra.sdkmod -R ZcarecroW/bl4-weather-time-ultra`.

## The SDK below it

This mod needs [oak2-mod-manager](https://github.com/bl-sdk/oak2-mod-manager). Its source was read for this project on 2026-12-30 (v0.3): nothing malicious found. Good to know: it asks GitHub once a day for a newer version, and **every** mod in `sdk_mods` runs its start code even when it is switched off. So remove mods you do not trust, switching them off is not enough.
