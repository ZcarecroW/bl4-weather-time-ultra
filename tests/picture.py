"""Draws the window as an HTML page from the simulated widgets, to look at the layout without the game.

    python -I tests/picture.py OUT.html [language] [--fonts FOLDER]

FOLDER holds the game's own fonts (Industry-Medium.ttf, Industry-Bold.ttf, ...); without them the browser takes another one."""

import base64
import html
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402


def css(tint: object) -> str:
    def back(v: float) -> int:
        return round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))
    return f"rgba({back(tint.R)},{back(tint.G)},{back(tint.B)},{tint.A})"


def scenes(game: Any) -> Any:
    """Name of the picture and what is done before it is taken."""
    d, window = game.director, game.package.window
    yield "start", lambda: None
    yield "weather", lambda: vars(window).update(tab="weather", group="combo")
    yield "explained", lambda: vars(window).update(group="vanilla", _chosen=(515.0, 440.0))
    yield "storms", lambda: vars(window).update(group="storm", region="snow", _chosen=None)
    yield "quiet", lambda: vars(window).update(group="quiet", region="", _chosen=(515.0, 440.0))
    yield "stories", lambda: (vars(window).update(tab="stories", region=""),
                              game.settings.silence({"morning_mist", "endless_drizzle", "wind_change", "heavy_season", "dry_spell", "sea_of_fog", "angry_sky"}))
    yield "madness", lambda: (vars(window).update(theme="madness"), d.freeze(True))
    yield "mixes", lambda: vars(window).update(tab="lottery")
    yield "tickets", lambda: vars(window).update(tickets_of="combo")
    yield "time", lambda: (vars(window).update(tab="time"), d.freeze(False), d.set_clock("speed"))
    yield "loop", lambda: (d.set_loop(18.5, 20.0, 0.5), d.freeze(True))
    yield "settings", lambda: vars(window).update(tab="settings")
    yield "question", lambda: (d.freeze(False), window.ask(d.rules.weather("frozen_desert", "snow")))
    yield "question2", lambda: (window.decide("no"), d.freeze(True), d.choose("thunder_fury"), d.tell("summer_storm"), window.ask(d.rules.story("rewind_day")))


def main(out: str, language: str, fonts: str) -> None:
    pages, seen = [], []
    with tempfile.TemporaryDirectory(prefix="wtu_") as tmp:
        game = se.Session(Path(tmp), language=language, guests=2)
        game.mod.version = tomllib.loads((se.MOD / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        game.settings.stories_on.value = True
        game.run(1.5)
        game.do(lambda: game.director.choose("thunder_fury"))
        game.press("F2")
        game.run(1.0)
        window = game.package.window
        for name, prepare in scenes(game):
            prepare()
            window._draw(game.pc)
            game.run(1.0)
            seen.append(name)
            divs = []
            for i in se.drawn(game):
                if i.cls in ("Button", "CheckBox", "Slider"):
                    continue
                look = f"color:{css(i.tint)};font:{700 if i.face == 'Bold' else 400} {i.font * 4 / 3}px/1.32 game" if i.cls == "TextBlock" else f"background:{css(i.tint)}"
                divs.append(f'<div style="left:{i.x}px;top:{i.y}px;width:{i.w}px;height:{i.h}px;z-index:{i.z};{look}">{html.escape(i.text)}</div>')
            pages.append(f'<section id="{name}">{"".join(divs)}</section>')
    faces = "".join(f"@font-face{{font-family:game;font-weight:{weight};src:url(data:font/ttf;base64,{base64.b64encode(file.read_bytes()).decode()})}}"
                    for weight, part in ((400, "Medium"), (700, "Bold")) for file in Path(fonts).glob(f"*{part}.ttf")) if fonts else ""
    Path(out).write_text(f'<!doctype html><meta charset="utf-8"><title>{language}: {" ".join(seen)}</title><style>{faces}body{{margin:0;background:#567}}'
                         'section{position:relative;width:1920px;height:1080px;background:linear-gradient(#6a8bb0,#c9b48a);isolation:isolate}'
                         'div{position:absolute;white-space:pre;box-sizing:border-box}</style>' + "".join(pages), encoding="utf-8")


if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if a != "--fonts"]
    folder = words.pop(sys.argv[1:].index("--fonts")) if "--fonts" in sys.argv else ""
    main(words[0], words[1] if len(words) > 1 else "en", folder)
