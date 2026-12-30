/** Every page, on a desktop and on a phone: no error, nothing foreign, nothing too wide, usable for everybody. */
import { expect, test } from '@playwright/test';
import { readFileSync, readdirSync } from 'node:fs';

const names = readdirSync(new URL('../../src/content/docs/', import.meta.url)).filter((name) => name.endsWith('.mdx') && name !== '404.mdx').map((name) => (name === 'index.mdx' ? '' : name.replace('.mdx', '/')));
const axe = readFileSync(new URL('../../node_modules/axe-core/axe.min.js', import.meta.url), 'utf8');

for (const start of ['', 'de/']) for (const name of names) {
  test(`/${start}${name}`, async ({ page }, info) => {
    const trouble: string[] = [];
    page.on('console', (message) => { if (['error', 'warning'].includes(message.type())) trouble.push(message.text()); });
    page.on('pageerror', (error) => trouble.push(String(error)));
    page.on('requestfailed', (request) => trouble.push(`failed: ${request.url()}`));
    page.on('response', (answer) => { if (answer.status() >= 400) trouble.push(`${answer.status()} ${answer.url()}`); });
    page.on('request', (request) => { if (!/^(http:\/\/localhost:4330\/|data:|blob:)/.test(request.url())) trouble.push(`foreign: ${request.url()}`); });
    await page.goto(start + name);
    await page.waitForLoadState('networkidle');
    for (const image of await page.locator('main img').all()) { await image.scrollIntoViewIfNeeded(); await expect(image).toHaveJSProperty('complete', true); expect(await image.evaluate((one: HTMLImageElement) => one.naturalWidth)).toBeGreaterThan(0); }
    const width = info.project.name === 'phone' ? [412, 360] : [1366, 1920, 800];
    for (const w of width) {
      await page.setViewportSize({ width: w, height: 860 });
      const over = await page.evaluate(() => { const wide = document.documentElement.clientWidth; return [...document.querySelectorAll('main *')].filter((one) => { const r = one.getBoundingClientRect(); return r.width && r.right > wide + 1 && !one.closest('.wide, pre, .chips, .kinds, svg, sky-stage, .sky, .sr-only, [hidden]'); }).slice(0, 3).map((one) => `${one.tagName}.${one.className}`); });
      expect(over, `${w} px`).toEqual([]);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${w} px`).toBeLessThanOrEqual(0);
    }
    await page.setViewportSize({ width: width[0], height: 860 });
    // through the console of the browser, so the page's own policy may stay as it is
    const found = await page.evaluate(`${axe}; axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa', 'best-practice'] }).then((r) => r.violations.map((v) => v.id + ': ' + v.nodes[0].target))`);
    expect(found).toEqual([]);
    expect(trouble).toEqual([]);
  });
}
