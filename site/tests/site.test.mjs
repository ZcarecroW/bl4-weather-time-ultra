/** Checks of the finished site: node --test, after pnpm build. No packages, no browser. */
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { test } from 'node:test';
import { paint, styleOf } from '../src/lib/sky.ts';

const root = new URL('..', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const mod = JSON.parse(read('src/data/mod.json'));
const docs = readdirSync(new URL('src/content/docs/', root)).filter((name) => name.endsWith('.mdx') && name !== '404.mdx');
const pages = docs.flatMap((name) => { const path = name === 'index.mdx' ? '' : name.replace('.mdx', '/'); return [`dist/${path}index.html`, `dist/de/${path}index.html`]; });

test('the numbers in the texts are those of the mod', () => {
  const count = (group) => mod.looks.filter((one) => one.group === group).length;
  const told = { looks: 210, vanilla: 16, dlc: 4, combo: 60, fresh: 130, stories: 123, moments: 18, loops: 9, languages: 14 };
  assert.deepEqual({ looks: mod.looks.length, vanilla: count('vanilla'), dlc: count('dlc'), combo: count('combo'), fresh: mod.looks.filter((one) => one.who === 'file').length, stories: mod.stories.length,
    moments: mod.moments.length, loops: mod.loops.length, languages: mod.languages.length }, told, 'the mod has grown: change the texts in src/content/docs, then the numbers here');
  for (const tongue of ['', 'de/']) {
    const words = read(`src/content/docs/${tongue}weather.mdx`) + read(`src/content/docs/${tongue}index.mdx`) + read(`src/content/docs/${tongue}time.mdx`) + read(`src/content/docs/${tongue}settings.mdx`);
    for (const number of [210, 16, 60, 130, 123, 18, 9, 14]) assert.match(words, new RegExp(`\\b${number}\\b`), `${tongue || 'en/'}: ${number}`);
  }
});

test('every weather can be drawn at every hour, everywhere', () => {
  for (const one of mod.looks) for (const region of ['grass', 'snow', 'desert', 'crater', 'prison', 'home']) for (let hour = 0; hour <= 24; hour += 1.5) {
    const { vars } = paint(one.sky, hour, region);
    for (const [name, value] of Object.entries(vars)) assert.ok(/^#[0-9a-f]{6}$/.test(value) || (value !== '' && Number.isFinite(Number(value))), `${one.id} ${region} ${hour}: --${name} is ${value}`);
    assert.ok(!styleOf(vars).includes('NaN'));
  }
});

test('stories only name weathers and parts that exist', () => {
  const known = new Set(mod.looks.map((one) => one.id));
  for (const story of mod.stories) for (const beat of Object.values(story.beats)) {
    for (const [look] of beat.looks) assert.ok(known.has(look), `${story.id}: ${look}`);
    for (const [next] of beat.next) assert.ok(next === '-' || next in story.beats, `${story.id}: ${next}`);
  }
});

test('both languages have the same pages', () => {
  assert.deepEqual(readdirSync(new URL('src/content/docs/de/', root)).sort(), docs.sort());
  for (const page of pages) assert.ok(existsSync(new URL(page, root)), page);
});

test('a page loads nothing from anybody else, and its policy says so', () => {
  for (const page of [...pages, 'dist/404.html']) {
    const html = read(page);
    assert.match(html, new RegExp(`<html[^>]*lang="${page.startsWith('dist/de/') ? 'de' : 'en'}"`), page);
    assert.match(html, /http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'/, page);
    for (const [tag] of html.matchAll(/<(script|img|iframe|source|video|audio)\b[^>]*>/g)) assert.doesNotMatch(tag, /\s(src|srcset)="(https?:)?\/\//, `${page}: ${tag}`);
    for (const [tag] of html.matchAll(/<link\b[^>]*>/g)) if (/rel="(stylesheet|preload|modulepreload|icon|shortcut icon)"/.test(tag)) assert.doesNotMatch(tag, /href="(https?:)?\/\//, `${page}: ${tag}`);
    assert.match(html, /<meta name="description" content="[^"]{40,}/, page);
  }
});

test('the download links lead to the newest release', () => {
  const [newest] = JSON.parse(read('src/data/release.json'));
  for (const page of ['dist/index.html', 'dist/de/install/index.html', 'dist/download/index.html']) {
    const html = read(page);
    for (const end of ['.sdkmod', '.zip', '.pak']) assert.ok(html.includes(newest.files.find((file) => file.name.endsWith(end)).url), `${page}: ${end}`);
  }
  for (const file of newest.files.filter((one) => one.name !== 'SHA256SUMS.txt')) assert.ok(read('dist/download/index.html').includes(file.sha256), file.name);
});
