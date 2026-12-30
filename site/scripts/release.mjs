/** Asks GitHub for the releases of the mod and writes src/data/release.json, so every download link and checksum on the site is the real one.
 *  Runs before the site is built. Readers of the site never talk to GitHub's API. */
import { writeFileSync, readFileSync, existsSync, mkdirSync } from 'node:fs';

const REPO = 'ZcarecroW/bl4-weather-time-ultra';
const OUT = new URL('../src/data/release.json', import.meta.url);
const START = `https://github.com/${REPO}/releases/download/`;
const token = process.env.GITHUB_TOKEN;

function check(ok, what) { if (!ok) throw new Error(`the answer of GitHub looks wrong: ${what}`); }

async function ask() {
  const answer = await fetch(`https://api.github.com/repos/${REPO}/releases?per_page=30`, { headers: { Accept: 'application/vnd.github+json', ...(token ? { Authorization: `Bearer ${token}` } : {}) }, signal: AbortSignal.timeout(20000) });
  check(answer.ok, answer.status);
  const all = (await answer.json()).filter((one) => !one.draft);
  check(all.length, 'no releases');
  return all.map((one) => {
    check(/^v\d+\.\d+\.\d+(-alpha)?$/.test(one.tag_name), one.tag_name);
    return {
      tag: one.tag_name, version: one.tag_name.slice(1), alpha: one.prerelease, date: one.published_at.slice(0, 10), page: `https://github.com/${REPO}/releases/tag/${one.tag_name}`,
      files: one.assets.map((file) => {
        check(file.browser_download_url.startsWith(START) && /^[\w.]+$/.test(file.name), file.name);
        check(file.digest === null || /^sha256:[0-9a-f]{64}$/.test(file.digest), file.name);
        return { name: file.name, size: file.size, sha256: file.digest?.slice(7) ?? '', url: file.browser_download_url };
      }),
    };
  });
}

try {
  const releases = await ask();
  mkdirSync(new URL('.', OUT), { recursive: true });
  writeFileSync(OUT, JSON.stringify(releases, null, 1));
  console.log(`newest release: ${releases[0].version} of ${releases[0].date}, ${releases[0].files.length} files`);
} catch (error) {
  if (process.env.CI || !existsSync(OUT)) throw error;
  console.warn(`GitHub did not answer (${error.message}); using the data of ${JSON.parse(readFileSync(OUT))[0].version}`);
}
