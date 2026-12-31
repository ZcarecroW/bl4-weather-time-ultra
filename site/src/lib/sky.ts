/** From the numbers of a weather (scripts/export_data.py) and an hour to the colours of the drawing. Used while the site is built, for the
 *  small pictures, and in the browser, for the living ones. */

export type Rgb = [number, number, number];
type Fall = [number, number, number, number];
export interface Sky {
  c: number; w: number; rain?: Fall; snow?: Fall; dust?: Fall; pollen?: Fall; tint?: Rgb[]; scatter?: Rgb[]; fog?: Fall; bolt?: number;
  aurora?: number[]; stars?: number[]; moon?: number[]; moonc?: Rgb; sun?: number; low?: number; size?: number; black?: number; k?: number; sat?: Rgb; con?: Rgb; gain?: Rgb;
}
export type Region = 'grass' | 'snow' | 'desert' | 'crater' | 'prison' | 'home';
export const FALLS = ['rain', 'snow', 'dust', 'pollen'] as const;
export type FallKind = (typeof FALLS)[number];

const hex = (text: string): Rgb => [1, 3, 5].map((i) => parseInt(text.slice(i, i + 2), 16) / 255) as Rgb;
const clamp = (v: number, low = 0, high = 1) => Math.min(high, Math.max(low, v));
export const mix = (a: Rgb, b: Rgb, t: number): Rgb => a.map((v, i) => v + (b[i] - v) * clamp(t)) as Rgb;
const times = (a: Rgb, b: Rgb): Rgb => a.map((v, i) => v * b[i]) as Rgb;
const luma = (c: Rgb) => c[0] * 0.299 + c[1] * 0.587 + c[2] * 0.114;
const screen = (linear: Rgb): Rgb => linear.map((v) => clamp(v) ** (1 / 2.2)) as Rgb;
const softer = (linear: Rgb): Rgb => linear.map((v) => clamp(v, 0, 1.2) ** (1 / 1.35)) as Rgb;
const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
export const css = (c: Rgb) => '#' + c.map((v) => Math.round(clamp(v) * 255).toString(16).padStart(2, '0')).join('');

// hour, top, middle, horizon
const DAY: [number, Rgb, Rgb, Rgb][] = ([
  [0, '#0a1038', '#1a2560', '#34418a'], [4.4, '#121749', '#352f74', '#6b4f8f'], [5.6, '#2f3580', '#a45a94', '#ff9a6e'], [6.8, '#3f84cc', '#93c4e6', '#ffdf9e'],
  [9, '#2f8ade', '#74bdf0', '#cfeaf2'], [12, '#2385e4', '#66b6f2', '#cdeef6'], [16.5, '#2f86d2', '#8ec6e4', '#f3e2b4'], [18.6, '#3c62b4', '#e0906c', '#ffc75c'],
  [19.8, '#2f2f7c', '#c0457a', '#ff7d47'], [20.7, '#181c56', '#542f80', '#b04c80'], [22, '#0d133f', '#1f2866', '#3d4690'], [24, '#0a1038', '#1a2560', '#34418a'],
] as [number, string, string, string][]).map(([h, ...c]) => [h, ...c.map(hex)] as [number, Rgb, Rgb, Rgb]);

// far, far in shade, middle, middle in shade, near, near in shade, snow on top
const LAND: Record<Region, string[]> = {
  grass: ['#8fc0ae', '#6699a0', '#8dbb55', '#5b8a45', '#4d7a35', '#345628', '#eef6ea'],
  snow: ['#9db8d6', '#7492b8', '#c3d6e8', '#8fadcb', '#7d9cbf', '#56739a', '#ffffff'],
  desert: ['#e0a878', '#b97657', '#dd7a3f', '#a34e2c', '#8f4529', '#61291d', '#f6dcb8'],
  crater: ['#a05c4e', '#74403c', '#8c3c2e', '#5c2422', '#4c2220', '#2f1417', '#e0a48c'],
  prison: ['#98a3ae', '#6f7b88', '#7f8b97', '#5a6570', '#4d5863', '#353e48', '#dfe6ec'],
  home: ['#a7a3cc', '#7b78a8', '#8f88b8', '#645d90', '#574f80', '#3a345c', '#efeaff'],
};

/** 0 at night, 1 by day. */
export const daylight = (hour: number) => smooth(5, 7.2, hour) * (1 - smooth(18.9, 20.9, hour));
const warmth = (hour: number) => Math.max(1 - Math.abs(hour - 6) / 1.4, 1 - Math.abs(hour - 19.2) / 1.7, 0);

/** The colour of a light of so many kelvin. */
function kelvin(k: number): Rgb {
  const t = k / 100;
  const r = t <= 66 ? 1 : clamp((329.7 * (t - 60) ** -0.1332) / 255);
  const g = t <= 66 ? clamp((99.47 * Math.log(t) - 161.12) / 255) : clamp((288.12 * (t - 60) ** -0.0755) / 255);
  const b = t >= 66 ? 1 : t <= 19 ? 0 : clamp((138.52 * Math.log(t - 10) - 305.04) / 255);
  return [r, g, b];
}

const band = (hour: number): Rgb[] => {
  const at = Math.max(1, DAY.findIndex(([h]) => h >= hour)), [h0, ...before] = DAY[at - 1], [h1, ...after] = DAY[at];
  return before.map((c, i) => mix(c, after[i], (hour - h0) / (h1 - h0)));
};

export interface Paint { vars: Record<string, string>; falls: { kind: FallKind; amount: number; colour: Rgb }[]; night: number; wind: number; bolt: number; dark: boolean }

export function paint(sky: Sky, hour: number, region: Region = 'grass'): Paint {
  hour = ((hour % 24) + 24) % 24;
  // a sun that stays low all day has the sky of early morning until noon, and that of late afternoon afterwards
  const over = smooth(11.2, 13.6, hour), slow = sky.low !== undefined && hour > 6.9 && hour < 18.2;
  const [top, middle, low] = slow ? band(6.9 + (hour - 6.9) * 0.12).map((c, i) => mix(c, band(18.2 - (18.2 - hour) * 0.12)[i], over)) : band(hour);
  const dim = sky.sun === undefined ? 1 : 0.12 + 0.88 * Math.sqrt(sky.sun);
  const day = daylight(hour) * dim, warm = Math.max(warmth(hour), slow ? 0.5 : 0) * (sky.sun === undefined ? 1 : 0.5);
  const sun = kelvin(sky.k ?? (warm > 0.3 ? 3600 : 5800));

  // the tint of the sky, by day and by night; 0.36 is what the game's own nights have
  const tintDay = sky.tint?.[0] ?? [1, 1, 1], tintNight = (sky.tint?.[1] ?? [0.36, 0.36, 0.36]).map((v) => clamp(v / 0.36, 0.15, 2.2)) as Rgb;
  const tint = mix(tintNight, softer(tintDay as Rgb), daylight(hour));
  const scatter = sky.scatter ? mix(sky.scatter[1], sky.scatter[0], daylight(hour)) : undefined;
  const grey = clamp((sky.c - 0.35) * 0.85) * (scatter ? 0.3 : 1);
  const heavens = [top, middle, low].map((c, i) => {
    let found = mix(c, (c.map((v) => v * (0.16 + 0.84 * dim)) as Rgb), daylight(hour));
    if (scatter) {
      const strong = Math.max(...scatter, 0.01), bright = luma(found);
      found = mix(found, scatter.map((v) => clamp(((v / strong) ** 0.7) * (bright * 0.95 + 0.22))) as Rgb, [0.75, 0.72, 0.5][i]);
    }
    found = mix(found, [1, 1, 1].map((_, j) => luma(found) * [0.92, 0.98, 1.06][j]) as Rgb, grey);
    if (sky.k !== undefined && i > 0) found = mix(found, times(sun, [luma(found) * 1.5, luma(found) * 1.5, luma(found) * 1.5]), 0.22 * i * day);
    return times(found, tint) as Rgb;
  });

  const ambient = mix(times([0.3, 0.36, 0.62], mix([1, 1, 1], tintNight, 0.7)), times([1, 1, 1], mix([1, 1, 1], softer(tintDay as Rgb), 0.85)), day);
  const lit = times(ambient, mix([1, 1, 1], times(sun, [1.1, 0.98, 0.95]), Math.max(warm * 0.75, sky.k ? 0.45 * day : 0)));
  const mist = sky.fog ? times(screen([sky.fog[1], sky.fog[2], sky.fog[3]].map((v) => v ** 2.2) as Rgb), mix([0.3, 0.33, 0.44], [1, 1, 1], Math.max(day, 0.12))) : heavens[2];
  const thick = sky.fog ? 1 - Math.exp(-sky.fog[0] * 3.4) : 0.04;
  const grade = (c: Rgb): Rgb => {
    let found = c;
    if (sky.gain) found = times(found, sky.gain);
    if (sky.con) found = found.map((v, i) => 0.42 + (v - 0.42) * sky.con![i]) as Rgb;
    if (sky.sat) { const l = luma(found); found = found.map((v, i) => l + (v - l) * sky.sat![i]) as Rgb; }
    return found.map((v) => clamp(v)) as Rgb;
  };
  const land = LAND[region].map((c, i) => {
    const layer = i < 2 ? 0 : i < 4 ? 1 : 2;
    const found = times(hex(c), i % 2 ? mix(ambient, lit, 0.35) : lit);
    return i === 6 ? times(hex(c), lit) : mix(found, heavens[2], [0.42, 0.12, 0][layer] * (0.6 + 0.4 * day));
  });
  const cloud = mix(times(sky.c > 0.75 ? [0.62, 0.66, 0.72] : [0.98, 0.98, 1], lit), heavens[1], 0.3), cloudLow = mix(times(cloud, [0.74, 0.76, 0.84]), heavens[1], 0.2);
  const night = clamp((1 - day) * (sky.stars?.[1] ?? 0.75) + day * 0, 0, 1);
  const stars = clamp(Math.max(night, (sky.stars?.[0] ?? 0) * (1 - luma(heavens[0]) * 1.35)) * (1 - thick * 0.9) * (1 - clamp(sky.c - 0.3)));
  const glow = sky.aurora ? sky.aurora[1] * (1 - day) + sky.aurora[0] * day * 0.5 : 0;
  const auroraTint = sky.tint && sky.aurora ? sky.tint[1] : ([0.26, 0.9, 0.62] as Rgb);
  const strong = Math.max(...auroraTint, 0.01), weak = Math.min(...auroraTint);
  const aurora = auroraTint.map((v) => clamp(((v - weak * 0.75) / (strong - weak * 0.75)) ** 0.8)) as Rgb;

  // sun from 6 to 20 o'clock, moon the rest: from left to right, highest in the middle
  const arc = (t: number): [number, number] => [140 + t * 1320, 640 - Math.sin(clamp(t) * Math.PI) * 500];
  const way = (hour - 5.7) / 14.4, [sx, high] = arc(sky.low === undefined ? way : Math.min(way, 0.17) * (1 - over) + Math.max(way, 0.83) * over);
  const sy = sky.low === undefined ? high : Math.max(high, 640 - 520 * Math.sin((sky.low * Math.PI) / 180));
  const [mx, my] = arc((((hour - 19.4 + 24) % 24) / 11.2));
  const moon = sky.moon ? mix([sky.moon[1], 0, 0], [sky.moon[0], 0, 0], daylight(hour))[0] : 1;
  const out: Record<string, string> = {
    s1: css(grade(heavens[0])), s2: css(grade(mix(heavens[0], heavens[1], 0.5))), s3: css(grade(heavens[1])), s4: css(grade(mix(heavens[1], heavens[2], 0.55))), s5: css(grade(heavens[2])),
    l1: css(grade(mix(land[0], mist, thick * 0.55))), l1s: css(grade(mix(land[1], mist, thick * 0.55))), l2: css(grade(mix(land[2], mist, thick * 0.3))), l2s: css(grade(mix(land[3], mist, thick * 0.3))),
    l3: css(grade(mix(land[4], mist, thick * 0.12))), l3s: css(grade(mix(land[5], mist, thick * 0.12))), cap: css(grade(land[6])),
    ink: css(mix([0.05, 0.07, 0.14], [0.02, 0.03, 0.08], 1 - day)), lamp: css(grade(mix([1, 0.62, 0.22], [1, 0.82, 0.42], 1 - day))),
    cl: css(grade(cloud)), cls: css(grade(cloudLow)), fog: css(grade(mist)), f1: (thick * 0.82).toFixed(2), f2: (thick * 0.6).toFixed(2), f3: (thick * 0.34).toFixed(2),
    st: stars.toFixed(2), au: css(grade(mix(aurora, [1, 1, 1], 0.12))), au2: css(grade([aurora[2] * 0.6 + 0.3, aurora[0] * 0.6, aurora[1] * 0.5 + 0.5])), ao: clamp(glow / 7).toFixed(2),
    sx: sx.toFixed(0), sy: sy.toFixed(0), so: (hour > 5 && hour < 20.8 ? clamp(1.15 - grey * 0.85 - thick * 0.6) : 0).toFixed(2), sc: css(grade(mix(sun, [1, 1, 0.86], 0.45))), sd: sky.black ? '1' : '0', ss: clamp((sky.size ?? 4) / 6, 1, 3.2).toFixed(2),
    mx: mx.toFixed(0), my: my.toFixed(0), mo: (hour > 19 || hour < 6.6 ? clamp(1.1 - grey * 0.7 - thick * 0.6) * clamp(moon * 3) : 0).toFixed(2), ms: (0.8 + clamp(moon, 0, 5) * 0.32).toFixed(2),
    bo: (sky.bolt ?? 0) > 0.6 ? '1' : '0', mc: css(grade(mix(sky.moonc ?? [0.86, 0.9, 1], [1, 1, 1], 0.12))),
  };
  const bright = 0.42 + 0.58 * Math.max(day, 0.25);
  const falls = FALLS.flatMap((kind) => {
    const fall = sky[kind];
    if (!fall) return [];
    const plain = screen([fall[1], fall[2], fall[3]] as Rgb);
    const own = Math.max(...plain) - Math.min(...plain) > 0.12 || luma(plain) < 0.35 ? 1 : 0.75;      // coloured rain keeps its colour at night
    return [{ kind, amount: fall[0], colour: grade(plain.map((v) => v * (own === 1 ? 0.72 + 0.28 * bright : bright)) as Rgb) }];
  });
  return { vars: out, falls, night: 1 - day, wind: sky.w, bolt: sky.bolt ?? 0, dark: luma(heavens[1]) < 0.42 };
}

export const styleOf = (vars: Record<string, string>) => Object.entries(vars).map(([key, value]) => `--${key}:${value}`).join(';');
