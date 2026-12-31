// The colours of every weather by day and by night, for the preview in the mod's window: src/weather_time_ultra/tints.py.
// They come from the same drawing as the pictures of this site, so window and site always agree.
//
//     python -I site/scripts/export_data.py && node site/scripts/tints.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { paint } from '../src/lib/sky.ts';

const root = new URL('../../', import.meta.url);
const { looks } = JSON.parse(readFileSync(new URL('site/src/data/mod.json', root), 'utf8'));
const bands = (sky, hour, region) => { const { vars } = paint(sky, hour, region); return [vars.s1, vars.s3, vars.s5].map((c) => c.slice(1)).join(''); };
const rows = looks.map((look) => `    "${look.id}": "${bands(look.sky, 13, look.region ?? 'grass')} ${bands(look.sky, 23, look.region ?? 'grass')}",`);
writeFileSync(new URL('src/weather_time_ultra/tints.py', root), `"""How every weather is coloured by day and by night: top, middle and horizon of its sky, for the preview in the window. Made by
site/scripts/tints.mjs from the recipes; a drawing, not a measurement."""

from __future__ import annotations

TINTS: dict[str, str] = {
${rows.join('\n')}
}


def bands(look: str) -> list[tuple[float, float, float]]:
    """Three colours of the day, then three of the night, 0 to 1."""
    text = TINTS.get(look, "").replace(" ", "")
    parts = [int(text[i:i + 2], 16) / 255.0 for i in range(0, len(text), 2)]
    return [(parts[i], parts[i + 1], parts[i + 2]) for i in range(0, len(parts), 3)]


def veil_of(look: str, night: bool) -> tuple[tuple[float, float, float] | None, float]:
    """The colour of this weather as a veil, and how strong: the further its sky is from an ordinary one, the more. None for a grey one."""
    of_it, usual = bands(look), bands("clear")
    if not of_it:
        return None, 0.0
    first = 3 if night else 0
    own, plain = ([sum(band[i] for band in part[first:first + 3]) / 3.0 for i in range(3)] for part in (of_it, usual))
    bright, normal = sum(own) / 3.0 or 1e-6, sum(plain) / 3.0
    hue = [value / bright - other / normal for value, other in zip(own, plain)]
    strength = min(0.14, 0.09 * sum(map(abs, hue)))
    if strength < 0.03:
        return None, 0.0
    most = max(max(own), 1e-6) / (0.3 if night else 0.85)                    # a bright colour would wash out a dark picture
    return (own[0] / most, own[1] / most, own[2] / most), round(strength, 3)
`);
console.log(`${rows.length} weathers`);
