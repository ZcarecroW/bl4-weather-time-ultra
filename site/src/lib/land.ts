/** The landscapes, drawn once while the site is built: ink outlines, a lit and a shaded side, a few scratches, like a comic panel.
 *  Every colour is a CSS variable, so one drawing serves noon, midnight and golden rain. Units: 1600 x 900. */

type Point = [number, number];

function dice(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const n = (v: number) => String(Math.round(v * 10) / 10);
const line = (points: Point[], close = false) => 'M' + points.map(([x, y]) => `${n(x)} ${n(y)}`).join('L') + (close ? 'Z' : '');

/** Points between two corners, a little beside the straight way. */
function rough(from: Point, to: Point, steps: number, by: number, roll: () => number): Point[] {
  const found: Point[] = [];
  for (let i = 1; i < steps; i++) {
    const t = i / steps + (roll() - 0.5) * (0.5 / steps);
    found.push([from[0] + (to[0] - from[0]) * t + (roll() - 0.5) * by, from[1] + (to[1] - from[1]) * t + (roll() - 0.5) * by]);
  }
  return [...found, to];
}

interface Ink { layer: 1 | 2 | 3; width: number }
const fill = (ink: Ink, d: string, shade = '') => `<path d="${d}" fill="var(--l${ink.layer}${shade})"/>`;
const stroke = (ink: Ink, d: string, width = 1, extra = '') =>
  `<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="${n(ink.width * width)}" stroke-linejoin="round" stroke-linecap="round"${extra}/>`;

/** A table mountain with a shaded side, layers of rock and hatching. */
function mesa(x: number, base: number, w: number, h: number, ink: Ink, roll: () => number): string {
  const lean = w * (0.1 + roll() * 0.08);
  const steps = Math.max(3, Math.round(h / 45));
  const top = base - h;
  const left = rough([x, base], [x + lean, top + h * 0.12], steps, w * 0.045, roll);
  const crown = rough([x + lean, top + h * 0.12], [x + w - lean * 0.8, top + h * 0.06], 6, h * 0.09, roll);
  const right = rough([x + w - lean * 0.8, top + h * 0.06], [x + w, base], steps, w * 0.045, roll);
  const outline: Point[] = [[x, base], ...left, ...crown, ...right];
  const edge = x + w * (0.52 + roll() * 0.12);
  const shade: Point[] = [[edge + w * 0.05, base], ...rough([edge + w * 0.05, base], [edge - w * 0.02, top + h * 0.1], steps + 1, w * 0.1, roll), ...crown.slice(3), ...right];
  const layers: string[] = [];
  for (let i = 1; i <= Math.round(h / 60); i++) {
    const y = top + h * (0.16 + i * 0.17) + roll() * 6;
    const begin = x + lean * (0.9 - (i * 0.8) / 6);
    layers.push(line([[begin, y], ...rough([begin, y], [begin + w * (0.2 + roll() * 0.3), y + 4], 3, 6, roll)]));
  }
  const hatch: string[] = [];
  for (let i = 0; i < w / 26; i++) {
    const hx = edge + (x + w - edge) * (0.12 + 0.7 * roll());
    const hy = top + h * (0.25 + 0.5 * roll());
    const len = 14 + roll() * h * 0.16;
    hatch.push(line([[hx, hy], [hx - len * 0.28, hy + len]]));
  }
  return fill(ink, line(outline, true)) + fill(ink, line(shade, true), 's') + stroke(ink, layers.join(''), 0.5) + stroke(ink, hatch.join(''), 0.45) + stroke(ink, line(outline));
}

/** A mountain with snow on it. */
function peak(x: number, base: number, w: number, h: number, ink: Ink, roll: () => number): string {
  const tip: Point = [x + w * (0.42 + roll() * 0.16), base - h];
  const steps = Math.max(4, Math.round(h / 42));
  const left = rough([x, base], tip, steps, w * 0.07, roll);
  const right = rough(tip, [x + w, base], steps, w * 0.07, roll);
  const ridge = rough(tip, [tip[0] + w * 0.08, base], steps, w * 0.09, roll);
  const cut = Math.ceil(steps * 0.52);
  const zigzag: Point[] = [];
  const from = right[cut - 1], to = left[left.length - 1 - cut] ?? left[0];
  for (let i = 1; i < 8; i++) zigzag.push([from[0] + ((to[0] - from[0]) * i) / 8, from[1] + ((to[1] - from[1]) * i) / 8 + (i % 2 ? h * 0.1 : -h * 0.03) * (0.7 + roll() * 0.6)]);
  const cap: Point[] = [...left.slice(left.length - 1 - cut), ...right.slice(0, cut), ...zigzag];
  const hatch: string[] = [];
  for (let i = 0; i < w / 34; i++) {
    const hy = base - h * (0.08 + 0.4 * roll());
    const hx = tip[0] + w * (0.1 + 0.24 * roll());
    hatch.push(line([[hx, hy], [hx + 9 + roll() * 12, hy + 22 + roll() * 20]]));
  }
  return fill(ink, line([[x, base], ...left, ...right], true)) + fill(ink, line([tip, ...right, [tip[0] + w * 0.08, base], ...ridge.slice(0, -1).reverse()], true), 's')
    + `<path d="${line(cap, true)}" fill="var(--cap)" opacity=".92"/>` + stroke(ink, hatch.join(''), 0.45) + stroke(ink, line([tip, ...ridge.slice(0, Math.round(steps * 0.6))]), 0.55)
    + stroke(ink, line([[x, base], ...left, ...right]));
}

/** Soft hills. */
function hills(base: number, high: number, ink: Ink, roll: () => number, waves = 3): string {
  const turn = roll() * 6.28;
  const at = (x: number) => base - high * (0.5 + 0.32 * Math.sin((x / 1600) * 6.28 * waves * 0.5 + turn) + 0.18 * Math.sin((x / 1600) * 6.28 * waves * 1.3 + turn * 2.1));
  const crest: Point[] = [];
  for (let x = -40; x <= 1640; x += 24) crest.push([x, at(x) + (roll() - 0.5) * 3]);
  const shade: Point[] = crest.map(([x, y]) => [x + 10, y + 26 + 34 * Math.abs(Math.sin(x / 130 + turn)) + roll() * 10]);
  const tufts: string[] = [];
  for (let i = 0; i < 46; i++) {
    const x = roll() * 1600, y = at(x) + 18 + roll() * 70;
    tufts.push(line([[x, y], [x + 5, y - 11]]), line([[x + 6, y], [x + 13, y - 9]]));
  }
  return fill(ink, line([[-40, 940], ...crest, [1640, 940]], true)) + fill(ink, line([[-40, 940], ...shade, [1640, 940]], true), 's') + stroke(ink, tufts.join(''), 0.4) + stroke(ink, line(crest));
}

/** The ground right in front, broken edge. */
function ridge(base: number, high: number, ink: Ink, roll: () => number, rubble = 9): string {
  const crest: Point[] = [];
  for (let x = -40; x <= 1640; x += 38 + roll() * 46) crest.push([x, base - high * (0.35 + 0.4 * Math.sin(x / 330 + 1.2) ** 2) - roll() * 16]);
  crest.push([1660, base - high * 0.5]);
  const shade: Point[] = crest.map(([x, y]) => [x, y + 24 + roll() * 26]);
  let rocks = '';
  for (let i = 0; i < rubble; i++) {
    const x = roll() * 1600, w = 26 + roll() * 60, y = base - 8 + roll() * 70;
    const rock: Point[] = [[x, y], [x + w * 0.14, y - w * 0.42], [x + w * 0.5, y - w * 0.6], [x + w * 0.86, y - w * 0.36], [x + w, y]];
    rocks += fill(ink, line(rock, true)) + fill(ink, line([[x + w * 0.5, y], rock[2], rock[3], rock[4]], true), 's') + stroke(ink, line(rock, true), 0.6);
  }
  const d = line([[-40, 940], ...crest, [1660, 940]], true);
  return fill(ink, d) + fill(ink, line([[-40, 940], ...shade, [1660, 940]], true), 's') + rocks + stroke(ink, line(crest));
}

function pine(x: number, base: number, h: number, ink: Ink, roll: () => number): string {
  const w = h * 0.42;
  const outline: Point[] = [[x, base - h], [x + w * 0.24, base - h * 0.66], [x + w * 0.14, base - h * 0.66], [x + w * 0.38, base - h * 0.36], [x + w * 0.24, base - h * 0.36], [x + w * 0.52, base],
    [x - w * 0.52, base], [x - w * 0.24, base - h * 0.36], [x - w * 0.38, base - h * 0.36], [x - w * 0.14, base - h * 0.66], [x - w * 0.24, base - h * 0.66]];
  const wobbled = outline.map(([px, py]): Point => [px + (roll() - 0.5) * 5, py + (roll() - 0.5) * 4]);
  return fill(ink, line(wobbled, true), 's') + `<path d="${line([wobbled[0], [x + w * 0.05, base - h * 0.7], [x - w * 0.2, base - h * 0.66]], true)}${line([[x - w * 0.12, base - h * 0.6], [x, base - h * 0.42], [x - w * 0.32, base - h * 0.37]], true)}" fill="var(--cap)" opacity=".85"/>`
    + stroke(ink, line(wobbled, true), 0.7);
}

const MILLS: Point[] = [[1240, 460], [1420, 540], [330, 450]];
const mast = ([x, top]: Point, base: number, ink: Ink) =>
  `<path d="M${n(x - 9)} ${n(base)}L${n(x - 4)} ${n(top)}L${n(x + 4)} ${n(top)}L${n(x + 9)} ${n(base)}Z" fill="var(--l2s)" stroke="var(--ink)" stroke-width="${n(ink.width * 0.7)}" stroke-linejoin="round"/>`;
/** The blades, apart from the land: in the living pictures they turn, and then only they are painted anew. */
function blades(ink: Ink): string {
  return MILLS.map(([x, top], i) => {
    const h = [250, 190, 290][i];
    const blade = `<path d="M-5 0L-9 ${n(-h * 0.2)}L-2 ${n(-h * 0.52)}L5 ${n(-h * 0.2)}L5 0Z" fill="var(--l2)" stroke="var(--ink)" stroke-width="${n(ink.width * 0.6)}" stroke-linejoin="round"/>`;
    return `<g transform="translate(${x} ${top})"><g class="rotor">${blade}<g transform="rotate(120)">${blade}</g><g transform="rotate(240)">${blade}</g><circle r="8" fill="var(--l2)" stroke="var(--ink)" stroke-width="${n(ink.width * 0.6)}"/></g></g>`;
  }).join('');
}

/** A mast that has seen better days, with cables. */
function pylon(x: number, base: number, h: number, ink: Ink, to: number): string {
  const d = `M${n(x - 26)} ${n(base)}L${n(x - 6)} ${n(base - h)}L${n(x + 6)} ${n(base - h)}L${n(x + 26)} ${n(base)}M${n(x - 22)} ${n(base - h * 0.2)}L${n(x + 17)} ${n(base - h * 0.42)}L${n(x - 13)} ${n(base - h * 0.62)}L${n(x + 9)} ${n(base - h * 0.84)}`
    + `M${n(x - 44)} ${n(base - h * 0.86)}L${n(x + 44)} ${n(base - h * 0.82)}M${n(x - 30)} ${n(base - h * 0.64)}L${n(x + 32)} ${n(base - h * 0.62)}`;
  const cable = `M${n(x + 44)} ${n(base - h * 0.82)}Q${n((x + to) / 2)} ${n(base - h * 0.4)} ${n(to)} ${n(base - h * 0.7)}`;
  return stroke(ink, d, 1.1) + stroke(ink, cable, 0.45);
}

function towers(base: number, ink: Ink, roll: () => number): string {
  let found = '';
  for (let x = -30; x < 1600; x += 150 + roll() * 90) {
    const w = 90 + roll() * 110, h = 130 + roll() * 210;
    const box: Point[] = [[x, base], [x + 5, base - h], [x + w * 0.3, base - h - 14], [x + w * 0.3, base - h - 40 * roll()], [x + w * 0.62, base - h - 16], [x + w - 4, base - h + 6], [x + w, base]];
    let lights = '';
    for (let i = 0; i < 7; i++) lights += `M${n(x + w * (0.14 + 0.3 * roll()))} ${n(base - h * (0.2 + 0.65 * roll()))}h9v13h-9z`;
    found += fill(ink, line(box, true)) + fill(ink, line([[x + w * 0.58, base], [x + w * 0.56, base - h - 12], ...box.slice(4)], true), 's') + `<path d="${lights}" fill="var(--lamp)"/>` + stroke(ink, line(box));
  }
  return found;
}

const FAR: Ink = { layer: 1, width: 3 }, MID: Ink = { layer: 2, width: 5 }, NEAR: Ink = { layer: 3, width: 7 };
/** A bank of fog with a soft, puffy edge: three of them, each a little lower and thicker. */
const FOG = (part: 1 | 2) => {
  const roll = dice(part * 91);
  return [0, 1, 2].map((i) => {
    const top = (part === 1 ? 300 : 560) + i * 95;
    let d = `M-60 940V${top}`;
    for (let x = -60; x < 1660;) { const w = 120 + roll() * 170, h = 26 + roll() * 44; d += `q${n(w / 2)} ${n(-h)} ${n(w)} ${n((roll() - 0.5) * 26)}`; x += w; }
    return `<path class="mist" d="${d}V940Z" fill="var(--fog)" style="opacity:calc(var(--f${part}) * ${[0.4, 0.55, 0.8][i]})"/>`;
  }).join('');
};

/** Three layers with fog between them. */
export function lands(): Record<string, string> {
  const r1 = dice(11), r2 = dice(23), r3 = dice(37), r4 = dice(51), r5 = dice(7);
  const desert = mesa(60, 660, 330, 230, FAR, r1) + mesa(560, 660, 210, 170, FAR, r1) + mesa(1180, 660, 380, 260, FAR, r1) + mesa(930, 660, 170, 120, FAR, r1) + FOG(1)
    + fill(MID, 'M-10 735L1610 715V940H-10Z') + mesa(-90, 750, 300, 260, MID, r1) + mesa(720, 745, 190, 250, MID, r1) + mesa(1330, 750, 330, 330, MID, r1) + mesa(415, 750, 170, 100, MID, r1) + FOG(2)
    + pylon(1130, 810, 210, NEAR, 1640) + ridge(850, 90, NEAR, r1, 11);
  const snow = peak(-120, 670, 480, 300, FAR, r2) + peak(700, 670, 520, 340, FAR, r2) + peak(330, 670, 460, 240, FAR, r2) + peak(1120, 670, 560, 290, FAR, r2) + FOG(1)
    + peak(1080, 770, 620, 300, MID, r2) + peak(-220, 770, 560, 250, MID, r2) + fill(MID, 'M-10 758Q400 700 800 750T1610 735V940H-10Z')
    + [250, 300, 372, 430, 980, 1035, 905].map((x, i) => pine(x, 775 + (i % 3) * 6, 84 + r2() * 56, MID, r2)).join('') + FOG(2)
    + [1290, 1370, 1462, 60].map((x) => pine(x, 836, 150 + r2() * 60, NEAR, r2)).join('') + ridge(860, 80, NEAR, r2, 4);
  const grass = hills(650, 130, FAR, r3, 4) + mesa(1010, 640, 230, 260, FAR, r3) + mesa(1290, 640, 150, 180, FAR, r3) + FOG(1)
    + mast(MILLS[0], 710, MID) + mast(MILLS[1], 730, MID) + hills(770, 120, MID, r3, 3) + mast(MILLS[2], 740, MID) + FOG(2) + ridge(860, 90, NEAR, r3, 6);
  const crater = mesa(-60, 660, 520, 300, FAR, r4) + mesa(1080, 660, 620, 340, FAR, r4) + mesa(520, 660, 240, 90, FAR, r4) + mesa(800, 660, 220, 120, FAR, r4) + FOG(1)
    + fill(MID, 'M-10 748L1610 728V940H-10Z') + `<path d="M560 742L640 756L700 744L790 762L880 746L1010 758L1120 742" fill="none" stroke="var(--lamp)" stroke-width="9" stroke-linejoin="round"/>` + mesa(120, 760, 230, 170, MID, r4) + mesa(1240, 760, 280, 230, MID, r4) + FOG(2)
    + pylon(420, 815, 170, NEAR, -40) + ridge(850, 100, NEAR, r4, 13);
  const prison = towers(690, FAR, r5) + FOG(1) + fill(MID, 'M-10 740H1610V940H-10Z') + stroke(MID, 'M-10 740H1610') + pylon(240, 790, 330, MID, 900) + pylon(900, 790, 330, MID, 1640) + FOG(2) + ridge(860, 70, NEAR, r5, 8);
  return { grass, snow, desert, crater, prison, home: grass };
}

/** What moves above the land, or falls: shapes that take their colour from where they are used. */
export function weather(): Record<string, string> {
  const roll = dice(77);
  const scatter = (count: number, draw: (x: number, y: number) => string, high = 900) => Array.from({ length: count }, () => draw(roll() * 1600, roll() * high)).join('');
  const star = (x: number, y: number, s: number) => `M${n(x)} ${n(y - s)}L${n(x + s * 0.24)} ${n(y - s * 0.24)}L${n(x + s)} ${n(y)}L${n(x + s * 0.24)} ${n(y + s * 0.24)}L${n(x)} ${n(y + s)}L${n(x - s * 0.24)} ${n(y + s * 0.24)}L${n(x - s)} ${n(y)}L${n(x - s * 0.24)} ${n(y - s * 0.24)}Z`;
  const puff = (x: number, y: number, s: number) => {
    const d = `M${n(x)} ${n(y)}q${n(-26 * s)} ${n(-2 * s)} ${n(-22 * s)} ${n(-22 * s)}q${n(4 * s)} ${n(-20 * s)} ${n(28 * s)} ${n(-16 * s)}q${n(10 * s)} ${n(-34 * s)} ${n(46 * s)} ${n(-24 * s)}q${n(26 * s)} ${n(-22 * s)} ${n(48 * s)} ${n(8 * s)}q${n(32 * s)} ${n(-6 * s)} ${n(30 * s)} ${n(24 * s)}q${n(-2 * s)} ${n(28 * s)} ${n(-34 * s)} ${n(30 * s)}Z`;
    const low = `M${n(x)} ${n(y)}q${n(-26 * s)} ${n(-2 * s)} ${n(-22 * s)} ${n(-22 * s)}q${n(20 * s)} ${n(16 * s)} ${n(52 * s)} ${n(9 * s)}q${n(26 * s)} ${n(9 * s)} ${n(46 * s)} ${n(-3 * s)}q${n(28 * s)} ${n(4 * s)} ${n(54 * s)} ${n(-14 * s)}q${n(-2 * s)} ${n(28 * s)} ${n(-34 * s)} ${n(30 * s)}Z`;
    return `<path d="${d}" fill="var(--cl)"/><path d="${low}" fill="var(--cls)"/><path d="${d}" fill="none" stroke="var(--ink)" stroke-width="${n(2.2 + s * 1.1)}" stroke-linejoin="round" opacity=".8"/>`;
  };
  const ribbon = (y: number, high: number, turn: number) => {
    const upper: Point[] = [], lower: Point[] = [];
    for (let x = -40; x <= 1640; x += 40) {
      const wave = Math.sin(x / 210 + turn) * 46 + Math.sin(x / 90 + turn * 1.7) * 14;
      lower.push([x, y + wave]);
      upper.push([x + 14, y + wave - high * (0.55 + 0.45 * Math.sin(x / 130 + turn * 2.3) ** 2)]);
    }
    return line([...lower, ...upper.reverse()], true);
  };
  return {
    stars: `<path fill="#fff" d="${scatter(90, (x, y) => star(x, y, 2.5 + roll() * 5), 600)}${scatter(9, (x, y) => star(x, y, 11 + roll() * 9), 420)}"/>`,
    aurora: `<path d="${ribbon(330, 190, 0.4)}" fill="var(--au)" opacity=".42"/><path d="${ribbon(300, 120, 0.9)}" fill="var(--au)" opacity=".5"/><path d="${ribbon(420, 150, 3.1)}" fill="var(--au2)" opacity=".4"/>`,
    clouds: puff(180, 210, 1.5) + puff(690, 150, 1.05) + puff(1150, 250, 1.8) + puff(1450, 120, 0.9),
    overcast: puff(-40, 170, 3.2) + puff(330, 130, 3.4) + puff(760, 180, 3.3) + puff(1130, 120, 3.6) + puff(1400, 230, 2.6) + puff(560, 260, 2.1),
    rain: `<path fill="none" stroke="var(--p)" stroke-width="5" stroke-linecap="round" d="${scatter(150, (x, y) => `M${n(x)} ${n(y)}l${n(-11 - roll() * 7)} ${n(44 + roll() * 34)}`)}"/>`,
    snow: `<path fill="none" stroke="var(--p)" stroke-width="13" stroke-linecap="round" d="${scatter(105, (x, y) => `M${n(x)} ${n(y)}h.1`)}"/><path fill="none" stroke="var(--p)" stroke-width="22" stroke-linecap="round" d="${scatter(26, (x, y) => `M${n(x)} ${n(y)}h.1`)}"/>`,
    dust: `<path fill="none" stroke="var(--p)" stroke-width="8" stroke-linecap="round" opacity=".75" d="${scatter(80, (x, y) => `M${n(x)} ${n(y)}q${n(50 + roll() * 50)} ${n(-14 + roll() * 28)} ${n(110 + roll() * 150)} ${n(-6 + roll() * 12)}`)}"/>`,
    pollen: `<path fill="none" stroke="var(--p)" stroke-width="12" stroke-linecap="round" opacity=".9" d="${scatter(60, (x, y) => `M${n(x)} ${n(y)}h.1`)}"/>`,
    rotors: blades(MID),
    bolt: `<path d="M1085 40L985 300L1062 292L960 560L1190 246L1106 252L1196 40Z" fill="#fff6c8" stroke="var(--ink)" stroke-width="8" stroke-linejoin="round"/>`,
  };
}
