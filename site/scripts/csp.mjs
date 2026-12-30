/** Writes a content security policy into every finished page: scripts only from this site, or inline ones with a known fingerprint; no
 *  connection to anybody else. GitHub Pages cannot send headers, so it is a <meta> element. */
import { createHash } from 'node:crypto';
import { readFile, readdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const INLINE = /<script(?![^>]*\ssrc=)([^>]*)>([\s\S]*?)<\/script>/g;
const DATA = /type="(application\/(ld\+)?json|speculationrules)"/;

export function policy(html) {
  const prints = new Set();
  for (const [, attributes, code] of html.matchAll(INLINE)) if (code.trim() && !DATA.test(attributes)) prints.add(`'sha256-${createHash('sha256').update(code).digest('base64')}'`);
  return ["default-src 'none'", `script-src 'self' 'wasm-unsafe-eval' ${[...prints].sort().join(' ')}`, "style-src 'self' 'unsafe-inline'", "img-src 'self' data:", "font-src 'self' data:", "connect-src 'self'",
    "worker-src 'self' blob:", "manifest-src 'self'", "base-uri 'none'", "form-action 'none'"].join('; ');
}

export default function onlyFromHere() {
  return { name: 'only-from-here', hooks: { 'astro:build:done': async ({ dir, logger }) => {
    const root = fileURLToPath(dir);
    const pages = (await readdir(root, { recursive: true })).filter((name) => name.endsWith('.html'));
    for (const name of pages) {
      const file = root + name, html = await readFile(file, 'utf8');
      if (/\son[a-z]+="/i.test(html.replace(/<script[\s\S]*?<\/script>/g, ''))) throw new Error(`${name} has an inline event handler, the policy would block it`);
      const put = html.replace(/<meta charset="?utf-8"?\s*\/?>/i, (found) => `${found}<meta http-equiv="Content-Security-Policy" content="${policy(html)}">`);
      if (put === html) throw new Error(`${name}: no place for the policy`);
      await writeFile(file, put);
    }
    logger.info(`policy written into ${pages.length} pages`);
  } } };
}
