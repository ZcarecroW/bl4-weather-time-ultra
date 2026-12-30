/** The page behind public/og.png: a sky, the name, the promise. Called by pictures.py. */
import { readFileSync, writeFileSync } from 'node:fs';
import { still } from '../src/lib/scene.ts';
import { symbols } from '../src/lib/defs.ts';

const mod = JSON.parse(readFileSync(new URL('../src/data/mod.json', import.meta.url), 'utf8'));
const { sky } = mod.looks.find((one) => one.id === 'aurora');
const { style, svg } = still({ sky, hour: 22.8, region: 'snow', crew: true });
const font = readFileSync(new URL('../node_modules/@fontsource-variable/saira/files/saira-latin-wdth-normal.woff2', import.meta.url)).toString('base64');
writeFileSync(process.argv[2], `<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:S;src:url(data:font/woff2;base64,${font}) format('woff2');font-weight:100 900;font-stretch:50% 125%}
${readFileSync(new URL('../src/styles/sky.css', import.meta.url), 'utf8')}
body{margin:0;inline-size:1200px;block-size:630px;overflow:hidden;font-family:S;font-stretch:80%}.sky{inline-size:1200px;block-size:630px}
h1{position:absolute;left:56px;top:34px;margin:0;font-size:112px;font-weight:900;line-height:.95;color:#fff;paint-order:stroke fill;-webkit-text-stroke:14px #0b0f1c;stroke-linejoin:round}h1 span{color:#f8bd4f;display:block}
p{position:absolute;left:56px;top:276px;margin:0;padding:12px 22px;font-size:34px;font-weight:700;background:#0c121b;color:#f1f5fb;border-radius:6px}b{color:#f2a92b}</style>
${symbols(['snow'])}<div class="sky" style="${style}">${svg}</div><h1>Make it night.<span>For everyone.</span></h1><p><b>Weather &amp; Time Ultra</b> for Borderlands 4</p>`);
