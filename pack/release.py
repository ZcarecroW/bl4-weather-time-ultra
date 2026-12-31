"""Makes a release that is installed by copying one file: tests, weather file, package, checksums, GitHub.

python -I pack/release.py --toolkit FOLDER              builds build/release/, publishes nothing
python -I pack/release.py --toolkit FOLDER --publish    the same, then the release on GitHub

The name of the release is the first heading of CHANGELOG.md: the version of pyproject.toml, with "-alpha" behind it as long as the owner has
not tried the mod in the running game (the SDK itself takes only numbers and dots, a mod called "1.0-alpha" does not load). GitHub shows an
alpha as pre-release. Every release gets a new number. The toolkit is not public, see README."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD, OUT = ROOT / "src" / "weather_time_ultra", ROOT / "build" / "release"
PAK = ROOT / "build" / "pack" / "WeatherTimeUltra_999_P.pak"
REPO = "https://github.com/ZcarecroW/bl4-weather-time-ultra"
SITE = "https://zcarecrow.github.io/bl4-weather-time-ultra/"
SDKMOD, BOTH, SUMS = "weather_time_ultra.sdkmod", "weather_time_ultra_with_weather_file.zip", "SHA256SUMS.txt"

NOTES = """{status}

**Install** (only the host; needs the [Python SDK](https://bl-sdk.github.io/oak2-mod-db/))
- **Quick:** put `{sdkmod}` into `Borderlands 4/sdk_mods/`. Do not unpack it.
- **With the new weathers:** unpack `{both}` into the folder `Borderlands 4`. It holds the same mod and the weather file.
- Friends who want to see the new weathers only need `{pak}` in `Borderlands 4/OakGame/Content/Paks/`, no SDK.

**Never installed a mod for this game?** [The guide]({site}install/) goes through every step. [Auf Deutsch]({site}de/install/)

**The real one?** `python -I pack/verify.py {sdkmod}` compares it with the source; checksums in `SHA256SUMS.txt`. [What the mod can do]({repo}/blob/main/SECURITY.md)

**Updating?** Close the game and replace the files. **Removing?** In the window: Settings, "Remove the mod". Nothing of it stays.

Start the game and press **F2** in the world. Nothing happens? Type `wtu` into the SDK console and add its answer to a [report]({repo}/issues).

{changes}
"""
ALPHA = ("> **Alpha: what is new in this version has not been tried in the running game yet**, earlier versions have. Built for build 26007962 "
         "(v1.11), the news tested in a simulated co-op session. "
         "There is nothing of it in your saves; a copy of them is still a good idea.")


def run(*command: object, cwd: Path = ROOT) -> str:
    done = subprocess.run([str(part) for part in command], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"stopped at: {' '.join(str(part) for part in command)}\n{done.stdout}{done.stderr}")
    return done.stdout.strip()


def gh(*command: object) -> str:
    """Always this repository, whatever the remotes of the folder are called."""
    return run("gh", "release", *command, "-R", REPO)


def newest() -> tuple[str, str]:
    """Name and text of the first entry of the changelog."""
    found = re.search(r"^## (\S+) [^\n]*\n(.*?)(?=^## |\Z)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M | re.S)
    number = tomllib.loads((MOD / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    if found is None or found[1] not in (number, f"{number}-alpha"):
        sys.exit(f"the first entry of CHANGELOG.md must be {number}-alpha, or {number} once the owner has tried it")
    return found[1], found[2].strip()


def checksum(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()


def build(toolkit: Path) -> list[Path]:
    python = (sys.executable, "-I")
    with ThreadPoolExecutor() as side_by_side:
        done = [side_by_side.submit(run, *python, "tests/run.py"), side_by_side.submit(run, *python, "tools/bl4.py", "sdk", "check", MOD, cwd=toolkit),
                side_by_side.submit(run, *python, "pack/build_pack.py", "--toolkit", toolkit)]
    print(*(part.result().splitlines()[-1] for part in done[:2]), sep="\n")
    done[2].result()
    run(*python, "tools/bl4.py", "sdk", "pack", MOD, "--pak", PAK, "-o", OUT, cwd=toolkit)
    print(run(*python, "pack/verify.py", OUT / SDKMOD).splitlines()[-1])
    game = OUT / "weather_time_ultra_release"                       # laid out like the game folder
    with zipfile.ZipFile(OUT / BOTH, "w", zipfile.ZIP_DEFLATED) as both:
        for file in (game / "sdk_mods" / SDKMOD, game / "OakGame" / "Content" / "Paks" / PAK.name):
            both.write(file, file.relative_to(game).as_posix())
    run(*python, "pack/verify.py", OUT / BOTH)                      # what SECURITY.md tells people to do must work with this very file
    files = [OUT / SDKMOD, OUT / BOTH, game / "OakGame" / "Content" / "Paks" / PAK.name]
    (OUT / SUMS).write_text("".join(f"{checksum(file)} *{file.name}\n" for file in files), encoding="utf-8", newline="\n")
    return [*files, OUT / SUMS]


def publish(version: str, news: str, files: list[Path]) -> None:
    """First a draft; it becomes visible only after its files were downloaded again and are the same."""
    alpha, tag = version.endswith("-alpha"), f"v{version}"
    run("git", "fetch", "-q", "origin")
    head = run("git", "rev-parse", "HEAD")
    if run("git", "status", "--porcelain") or head != run("git", "rev-parse", "origin/main"):
        sys.exit("commit and push to main first")
    known = {r["tagName"]: r["isDraft"] for r in json.loads(gh("list", "--json", "tagName,isDraft"))}
    if known.get(tag) is False:
        sys.exit(f"{tag} is already published: raise the version")
    if run("git", "ls-remote", "--tags", REPO, tag):              # GitHub would take it as it is, and lock the release to another commit
        sys.exit(f"the tag {tag} exists already without a release: look what it is, then delete it")
    with tempfile.TemporaryDirectory() as tmp:
        notes = Path(tmp) / "notes.md"
        notes.write_text(NOTES.format(status=ALPHA if alpha else "Tried in the running game.", sdkmod=SDKMOD, both=BOTH, pak=PAK.name,
                                      repo=REPO, site=SITE, changes="## What is new\n\n" + news), encoding="utf-8")
        # a draft of this version may be left from a run that stopped
        gh("edit" if tag in known else "create", tag, "--draft", "--target", head, "--title",
            version.replace("-", " "), "--notes-file", notes, f"--prerelease={str(alpha).lower()}")
        gh("upload", tag, *files, "--clobber")
        gh("download", tag, "-D", Path(tmp) / "again")
        again = {file.name: checksum(file) for file in (Path(tmp) / "again").iterdir()}
        if again != {file.name: checksum(file) for file in files}:
            sys.exit(f"what GitHub has is not what was built; the release stays a draft: {sorted(again)}")
    gh("edit", tag, "--draft=false", *([] if alpha else ["--latest"]))
    if run("git", "ls-remote", "--tags", REPO, tag).split()[:1] != [head]:
        sys.exit(f"{tag} is published, but does not point to {head}: tell the owner")
    locked = gh("view", tag, "--json", "isImmutable", "--jq", ".isImmutable") == "true"
    run("gh", "workflow", "run", "pages.yml", "-R", REPO, "--ref", "main")     # the download links of the site
    print(f"published: {REPO}/releases/tag/{tag} ({'locked: its files can never be changed' if locked else 'NOT LOCKED, see NOTES.md'})")


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--toolkit", type=Path, required=True)
    ask.add_argument("--publish", action="store_true")
    wish = ask.parse_args()
    version, news = newest()
    files = build(wish.toolkit.resolve())
    print(f"{version}: " + ", ".join(f"{file.name} ({file.stat().st_size // 1024 or 1} KB)" for file in files))
    if wish.publish:
        publish(version, news, files)


main()
