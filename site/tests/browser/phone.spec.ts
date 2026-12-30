/** What is different on a phone. */
import { expect, test } from '@playwright/test';

test('the menu opens and leads on', async ({ page, isMobile }) => {
  test.skip(!isMobile);
  await page.goto('de/install/');
  await page.locator('.sl-menu-button').click();
  await page.locator('#starlight__sidebar').getByRole('link', { name: 'Wetterlotterie' }).click();
  await expect(page).toHaveURL(/\/de\/lottery\/$/);
});

test('the start page offers the other language', async ({ page, isMobile }) => {
  test.skip(!isMobile);
  await page.goto('');
  await page.locator('header starlight-lang-select select:visible').selectOption({ label: 'Deutsch' });
  await expect(page).toHaveURL(/\/de\/$/);
});

test('searching on a phone shows the hits', async ({ page, isMobile }) => {
  test.skip(!isMobile);
  await page.goto('de/weather/');
  await page.getByRole('searchbox').fill('konfetti');
  await expect(page.locator('weather-gallery li:visible').first()).toBeInViewport();
});
