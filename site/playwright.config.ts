import { defineConfig, devices } from '@playwright/test';
// The browser that is on the PC anyway: no download. Needs a finished build (pnpm build).
const channel = process.env.CI ? 'chrome' : 'msedge';
export default defineConfig({
  testDir: 'tests/browser', fullyParallel: true, workers: 4, timeout: 30_000, reporter: 'line', forbidOnly: Boolean(process.env.CI),
  use: { baseURL: 'http://localhost:4330/bl4-weather-time-ultra/', channel, colorScheme: 'dark' },
  webServer: { command: 'pnpm astro preview --port 4330', url: 'http://localhost:4330/bl4-weather-time-ultra/', reuseExistingServer: !process.env.CI },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1366, height: 900 } } },
    { name: 'phone', testMatch: /pages|phone/, use: { ...devices['Pixel 7'], channel } },
  ],
});
