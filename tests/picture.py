"""Draws the window as an HTML page from the simulated widgets, to look at the layout without the game.
python -I tests/picture.py OUT.html [en|de]"""

import html
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as se  # noqa: E402


def css(tint: object) -> str:
    def back(v: float) -> int:
        return round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))
    return f"rgba({back(tint.R)},{back(tint.G)},{back(tint.B)},{tint.A})"


def main(out: str, language: str) -> None:
    pages = []
    with tempfile.TemporaryDirectory() as tmp:
        game = se.Session(Path(tmp), language=language, guests=2)
        game.run(1.5)
        game.do(lambda: game.director.choose("thunder_fury"))
        game.press("F2")
        for tab in ("weather", "stories", "lottery", "time", "settings"):
            game.package.window.tab = tab
            game.package.window._draw(game.pc)
            game.run(0.5)
            divs = [f'<div style="left:{i.x}px;top:{i.y}px;width:{i.w}px;height:{i.h}px;z-index:{i.z};'
                    + (f'color:{css(i.tint)};font-size:{i.font * 4 / 3}px' if i.cls == "TextBlock" else f"background:{css(i.tint)}")
                    + f'">{html.escape(i.text)}</div>' for i in se.drawn(game) if i.cls not in ("Button", "CheckBox", "Slider")]
            pages.append(f'<section id="{tab}">{"".join(divs)}</section>')
    Path(out).write_text('<meta charset="utf-8"><style>body{margin:0;background:#567}section{position:relative;width:1920px;height:1080px;'
                         'background:linear-gradient(#6a8bb0,#c9b48a)}div{position:absolute;white-space:nowrap;font-family:Roboto,Arial;'
                         'line-height:1.2;box-sizing:border-box}</style>' + "".join(pages), encoding="utf-8")


main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "en")
