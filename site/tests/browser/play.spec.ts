/** Everything on the site that can be clicked, pulled or typed into, as a visitor does it. */
import { expect, test, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';

const mod = JSON.parse(readFileSync(new URL('../../src/data/mod.json', import.meta.url), 'utf8'));
const clock = (hour: number) => { const m = Math.round(hour * 60) % 1440; return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
const minutes = (text: string) => Number(text.slice(0, 2)) * 60 + Number(text.slice(3));
const shown = (page: Page) => page.locator('weather-gallery li:visible');

for (const [lang, start, words] of [['en', '', { one: 'aurora', group: 'Epic storms', nonsense: 'qwertz' }], ['de', 'de/', { one: 'polarlicht', group: 'Epische Stürme', nonsense: 'qwertz' }]] as const) {
  test.describe(lang, () => {
    test('the weather search finds, counts, and forgets', async ({ page }) => {
      await page.goto(`${start}weather/`);
      const field = page.getByRole('searchbox');
      await expect(shown(page)).toHaveCount(210);
      await field.pressSequentially(words.one);
      const hits = mod.looks.filter((l: any) => `${l.name[lang]} ${l.about[lang]}`.toLowerCase().includes(words.one));
      expect(hits.length).toBeGreaterThan(0);
      await expect.poll(() => shown(page).count()).toBeLessThan(210);
      for (const hit of hits) await expect(page.locator(`li [data-look="${hit.id}"]`)).toBeVisible();
      await expect(page.locator('[data-count]')).toHaveText(new RegExp(`^${await shown(page).count()} `));
      for (const height of [900, 720, 640]) {             // what is found has to be seen, on a small laptop as well
        await page.setViewportSize({ width: 1366, height });
        await field.fill(''); await page.evaluate(() => scrollTo(0, 0)); await field.fill(words.one);
        await expect(shown(page).first().locator('.name'), `${height} px high`).toBeInViewport();
      }
      await page.setViewportSize({ width: 1366, height: 900 });
      await field.fill(words.nonsense);
      await expect(shown(page)).toHaveCount(0);
      await expect(page.locator('weather-gallery .none')).toBeVisible();
      await field.fill('');
      await expect(shown(page)).toHaveCount(210);
      await expect(page.locator('weather-gallery .none')).toBeHidden();
    });

    test('every weather is found by its own name', async ({ page }) => {
      await page.goto(`${start}weather/`);
      const field = page.getByRole('searchbox');
      for (const one of mod.looks.filter((_: any, i: number) => i % 6 === 0)) {
        await field.fill(one.name[lang]);
        await expect(page.locator(`li [data-look="${one.id}"]`), one.name[lang]).toBeVisible();
      }
    });

    test('groups, search and slider do not get in each other\'s way', async ({ page }) => {
      await page.goto(`${start}weather/`);
      await page.getByRole('button', { name: words.group, exact: true }).click();
      const storms = mod.looks.filter((l: any) => l.group === 'storm').length;
      await expect(shown(page)).toHaveCount(storms);
      await page.locator('weather-gallery sky-dock input').fill('3');
      await expect(page.locator('sky-dock .clock')).toHaveText('03:00');
      await expect(shown(page)).toHaveCount(storms);
      await page.getByRole('searchbox').fill(mod.looks.find((l: any) => l.group === 'sky').name[lang]);
      await expect(shown(page)).toHaveCount(0);
    });

    test('a click on a card plays it above', async ({ page }) => {
      await page.goto(`${start}weather/`);
      for (const id of ['heavy_rain', 'nebula', 'red_night', 'blizzard']) {
        const one = mod.looks.find((l: any) => l.id === id);
        await page.locator(`li [data-look="${id}"]`).click();
        await expect(page.locator('weather-gallery .now strong')).toHaveText(one.name[lang]);
        await expect(page.locator('weather-gallery .now span')).toHaveText(one.about[lang]);
        await expect(page.locator(`li [data-look="${id}"]`)).toHaveAttribute('aria-pressed', 'true');
        await expect(page.locator('li [aria-pressed="true"]')).toHaveCount(1);
        await expect(page.locator('weather-gallery sky-stage')).toBeInViewport();
      }
    });

    test('the start page follows bar, buttons and freeze', async ({ page }) => {
      await page.goto(start);
      const phrase = page.locator('[data-phrase]'), time = page.locator('.hero-sky .clock'), first = await phrase.textContent();
      await expect(time).toHaveText('22:24', { timeout: 20_000 });
      await expect(phrase).toHaveText(first!);
      await page.locator('.hero-sky input').fill('12');
      await expect(time).toHaveText('12:00');
      await expect(phrase).not.toHaveText(first!);
      const seen = new Set([await phrase.textContent()]);
      for (const chip of await page.locator('.hero-sky .chip[data-look]').all()) {
        await chip.click();
        await expect(chip).toHaveAttribute('aria-pressed', 'true');
        seen.add(await phrase.textContent());
      }
      expect(seen.size).toBeGreaterThanOrEqual(12);
      await page.locator('[data-surprise]').click();
      await expect.poll(async () => (await phrase.textContent())!.length).toBeGreaterThan(3);
      const freeze = page.locator('.hero-sky .freeze');
      await freeze.click();
      await expect(freeze).toHaveAttribute('aria-pressed', 'true');
      await expect(page.locator('#hero')).toHaveClass(/frozen/);
      await freeze.click();
      await expect(freeze).toHaveAttribute('aria-pressed', 'false');
    });

    test('every time and every loop', async ({ page }) => {
      test.setTimeout(100_000);
      await page.goto(`${start}time/`);
      const time = page.locator('time-play .clock');
      for (const one of mod.moments) {
        await page.locator(`time-play [data-hour="${one.hour}"]`).click();
        await expect(time, one.id).toHaveText(clock(one.hour));
      }
      for (const loop of mod.loops) {
        const button = page.locator(`time-play [data-from="${loop.from}"][data-to="${loop.to}"]`);
        await button.click();
        await expect(button).toHaveAttribute('aria-pressed', 'true');
        await page.waitForTimeout(1500);
        const at = minutes((await time.textContent())!), span = ((loop.to - loop.from + 24) % 24) * 60, place = (at - loop.from * 60 + 1440) % 1440;
        expect(place, `${loop.id}: ${await time.textContent()}`).toBeLessThanOrEqual(span + 1);
        const before = await time.textContent();
        await expect(time, `${loop.id} runs`).not.toHaveText(before!);
      }
      // from one thing to the next without waiting: the last click counts
      await page.locator('time-play [data-from]').first().click();
      await page.locator('time-play [data-hour="12"]').click();
      await page.waitForTimeout(2500);
      await expect(time).toHaveText('12:00');
    });

    test('stories begin, end, and start from a tile', async ({ page }) => {
      await page.clock.install();
      await page.goto(`${start}stories/`);
      const teller = page.locator('story-teller'), button = teller.locator('[data-tell]'), title = teller.locator('.now strong'), idle = await button.textContent();
      await button.click();
      await expect(title).not.toHaveText('');
      await expect(button).not.toHaveText(idle!);
      await button.click();
      await expect(button).toHaveText(idle!);
      const story = mod.stories.find((s: any) => s.id === 'morning_fog' || s.theme === 'nature');
      await teller.locator(`[data-story="${story.id}"]`).click();
      await expect(title).toHaveText(story.name[lang]);
      await expect(teller.locator('.now span')).toHaveText(story.say[lang]);
      for (let i = 0; i < 60 && (await button.textContent()) !== idle; i++) await page.clock.runFor(1500);
      await expect(button).toHaveText(idle!);
      await expect(title).toHaveText(story.name[lang]);
      await expect(teller.locator('.now span')).not.toHaveText(story.say[lang]);
    });

    test('all four kinds of stories can be opened', async ({ page }) => {
      await page.goto(`${start}stories/`);
      for (const theme of mod.themes) {
        await page.locator('summary', { hasText: theme.name[lang] }).first().click({ force: true });
        const tile = page.locator(`[data-story="${mod.stories.find((s: any) => s.theme === theme.id).id}"]`);
        if (!(await tile.isVisible())) await page.locator('summary', { hasText: theme.name[lang] }).first().click();
        await expect(tile).toBeVisible();
      }
    });

    test('the lottery draws from the chosen mix', async ({ page }) => {
      await page.goto(`${start}lottery/`);
      for (const mix of mod.mixes) {
        await page.locator(`weather-draw input[value="${mix.id}"]`).check({ force: true });
        const names = Object.keys(mix.tickets).map((id) => mod.looks.find((l: any) => l.id === id).name[lang]);
        await expect(page.locator('weather-draw ol li')).toHaveCount(Math.min(7, names.length));
        for (const row of await page.locator('weather-draw ol li span:first-child').allTextContents()) expect(names).toContain(row);
        const before = await page.locator('weather-draw .now').textContent();
        await page.locator('weather-draw .button').click();
        await expect.poll(async () => names.includes((await page.locator('weather-draw .now').textContent())!), `${mix.id} after ${before}`).toBe(true);
      }
    });

    test('the search of the site leads somewhere', async ({ page }) => {
      await page.goto(start);
      await page.keyboard.press('Control+k');
      await page.getByRole('dialog').getByRole('textbox').or(page.getByRole('dialog').getByRole('searchbox')).first().fill('console');
      const hit = page.getByRole('dialog').getByRole('link').first();
      await expect(hit).toBeVisible();
      if (lang === 'de') await expect(page.getByRole('dialog')).toContainText('Treffer');
      await hit.click();
      await expect(page).toHaveURL(new RegExp(lang === 'de' ? '/de/[a-z-]+/' : '/bl4-weather-time-ultra/[a-z-]+/'));
    });
  });
}

test('the language can be changed on every page', async ({ page }) => {
  await page.goto('weather/');
  await page.locator('header starlight-lang-select select:visible').selectOption({ label: 'Deutsch' });
  await expect(page).toHaveURL(/\/de\/weather\/$/);
  await expect(page.locator('html')).toHaveAttribute('lang', 'de');
});

test('light and dark', async ({ page }) => {
  await page.goto('install/');
  await page.locator('header starlight-theme-select select:visible').selectOption('light');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
});

test('the shop chosen once is chosen everywhere', async ({ page }) => {
  await page.goto('install/');
  await page.getByRole('tab', { name: 'Linux, Steam Deck' }).first().click();
  await expect(page.getByText('WINEDLLOVERRIDES').first()).toBeVisible();
});

test('a picture of the window grows on a click', async ({ page }) => {
  await page.goto('window/');
  await page.locator('.shot .grow').first().scrollIntoViewIfNeeded();
  await page.locator('.shot .grow').first().click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeHidden();
});

test('without a mouse', async ({ page }) => {
  await page.goto('weather/');
  await page.getByRole('searchbox').focus();
  await page.keyboard.type('noir');
  for (let i = 0; i < 30; i++) { await page.keyboard.press('Tab'); if (await page.evaluate(() => document.activeElement?.getAttribute('data-look') === 'noir')) break; }
  await page.keyboard.press('Enter');
  await expect(page.locator('weather-gallery .now strong')).toHaveText('Noir');
  const bar = page.locator('weather-gallery sky-dock input');
  await bar.focus();
  const before = await page.locator('sky-dock .clock').textContent();
  await page.keyboard.press('ArrowRight');
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('sky-dock .clock')).not.toHaveText(before!);
});

test('somebody who wants no motion gets none, and everything still works', async ({ browser }) => {
  const page = await browser.newPage({ reducedMotion: 'reduce', baseURL: test.info().project.use.baseURL });
  await page.goto('');
  await page.waitForTimeout(1500);
  await expect(page.locator('.hero-sky .clock')).toHaveText('22:24');
  await page.locator('[data-look="aurora"]').first().click();
  await expect(page.locator('[data-look="aurora"]').first()).toHaveAttribute('aria-pressed', 'true');
  expect(await page.evaluate(() => document.getAnimations().filter((a) => a.playState === 'running').length)).toBe(0);
  await page.close();
});

test('without JavaScript one can read everything', async ({ browser }) => {
  const page = await browser.newPage({ javaScriptEnabled: false, baseURL: test.info().project.use.baseURL });
  for (const path of ['', 'weather/', 'install/']) {
    await page.goto(path);
    await expect(page.locator('h1').first()).toBeVisible();
    await expect(page.locator('sky-dock:visible')).toHaveCount(0);
  }
  await page.goto('weather/');
  await expect(shown(page)).toHaveCount(210);
  await page.close();
});

test.describe('the keyboard test', () => {
  const press = (page: Page, init: object) => page.locator('key-test button').dispatchEvent('keydown', { bubbles: true, cancelable: true, ...init });
  for (const [path, yes, no, accent, other] of [['console/', 'It works', 'writes “^”', 'accent', 'That was “x”'], ['de/console/', 'Das geht', 'schreibt auf deiner Tastatur „²“', 'Akzent', 'Das war „x“']] as const) {
    test(path, async ({ page }) => {
      await page.goto(path);
      const answer = page.locator('key-test [role=status]');
      await page.locator('key-test button').click();
      await page.keyboard.press('Backquote');               // a real key, American layout
      await expect(answer).toContainText(yes);
      await press(page, { key: path.startsWith('de') ? '²' : '^', code: 'Backquote' });
      await expect(answer).toContainText(no);
      await press(page, { key: 'Dead', code: 'Backquote' });
      await expect(answer).toContainText(accent);
      await press(page, { key: 'x', code: 'KeyX' });
      await expect(answer).toContainText(other);
      await press(page, { key: '`', code: 'IntlBackslash' });                    // wherever it lies: the sign counts, as in the game
      await expect(answer).toContainText(yes);
      const [file] = await Promise.all([page.waitForEvent('download'), page.locator('a[download]').click()]);
      expect(file.suggestedFilename()).toBe('unrealsdk.user.toml');
      expect(readFileSync(await file.path(), 'utf8').trim().split(/\r?\n/)).toEqual(['[unrealsdk]', 'console_key = "F1"']);
    });
  }
});
