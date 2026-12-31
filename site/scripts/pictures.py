"""Pictures of the mod's window for the site, in both languages, and the picture that shows up when somebody shares a link.

    python -I site/scripts/pictures.py --fonts FOLDER [--browser msedge.exe]

FOLDER holds the game's own fonts (Industry-Medium.ttf, Industry-Bold.ttf), taken out of your own copy of the game; they never go into this
repository. Needed after every change of the window or of its words. Uses the layout that tests/picture.py draws, a Chromium browser without
a window, and sharp from the site's packages."""

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
SCENES = ("start", "weather", "explained", "storms", "quiet", "stories", "madness", "mixes", "tickets", "time", "loop", "settings", "question", "question2")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CROP = """import sharp from 'sharp'; const [, from, to] = process.argv;
await sharp(from).extract({ left: 130, top: 40, width: 1660, height: 1000 }).webp({ lossless: true, effort: 6 }).toFile(to);"""


def photograph(browser: str, page: Path, out: Path, width: int, height: int) -> None:
    profile = page.with_suffix(".profile")        # one each, or the calls would share a browser
    subprocess.run([browser, "--headless=new", "--no-first-run", f"--user-data-dir={profile}", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={width},{height}", "--virtual-time-budget=2500", f"--screenshot={out}", page.as_uri()], check=True, capture_output=True)
    for _ in range(60):                           # the browser returns before the file is there
        if out.is_file() and out.stat().st_size:
            return
        time.sleep(0.25)
    raise SystemExit(f"no picture: {out.name}")


def clear(folder: Path) -> None:
    """The browsers let go of their profiles a moment after the last picture."""
    for _ in range(40):
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        time.sleep(0.5)
    print(f"please delete: {folder}")


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--fonts", type=Path, required=True)
    ask.add_argument("--browser", default=EDGE)
    wish = ask.parse_args()
    target = SITE / "src" / "assets" / "window"
    target.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="wtu_pictures_"))
    with ThreadPoolExecutor(4) as pool:

        def scene(job: tuple[str, str]) -> None:
            tongue, name = job
            page = folder / f"{tongue}_{name}.html"
            page.write_text((folder / f"{tongue}.html").read_text(encoding="utf-8").replace("</style>", f"section{{display:none}}#{name}{{display:block}}</style>", 1), encoding="utf-8")
            photograph(wish.browser, page, page.with_suffix(".png"), 1920, 1080)
            subprocess.run(["node", "--input-type=module", "-e", CROP, str(page.with_suffix(".png")), str(target / f"{tongue}_{name}.webp")], check=True, cwd=SITE)

        for tongue in ("en", "de"):
            subprocess.run([sys.executable, "-I", str(ROOT / "tests" / "picture.py"), str(folder / f"{tongue}.html"), tongue, "--fonts", str(wish.fonts)], check=True)
        list(pool.map(scene, [(tongue, name) for tongue in ("en", "de") for name in SCENES]))
        subprocess.run(["node", str(SITE / "scripts" / "share.mjs"), str(folder / "share.html")], check=True, cwd=SITE)
        photograph(wish.browser, folder / "share.html", SITE / "public" / "og.png", 1200, 630)
    clear(folder)
    print(f"{2 * len(SCENES)} pictures of the window, 1 to share")


if __name__ == "__main__":
    main()
