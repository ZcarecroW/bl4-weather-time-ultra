import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightImageZoom from 'starlight-image-zoom';
import starlightLinksValidator from 'starlight-links-validator';
import onlyFromHere from './scripts/csp.mjs';

const repo = 'https://github.com/ZcarecroW/bl4-weather-time-ultra';
const both = (label, de, slug) => ({ label, translations: { de }, slug });

export default defineConfig({
  site: 'https://zcarecrow.github.io',
  base: '/bl4-weather-time-ultra',
  trailingSlash: 'always',
  compressHTML: true,
  vite: { build: { cssTarget: ['chrome116', 'edge116', 'firefox125', 'safari17', 'ios17'] } },
  integrations: [
    starlight({
      title: 'Weather & Time Ultra',
      description: 'Weather and time of day for your whole Borderlands 4 session. Only the host installs the mod.',
      logo: { src: './src/assets/logo.svg', alt: '' },
      favicon: '/favicon.svg',
      locales: { root: { label: 'English', lang: 'en' }, de: { label: 'Deutsch', lang: 'de' } },
      social: [{ icon: 'github', label: 'GitHub', href: repo }],
      customCss: ['@fontsource-variable/saira/wdth.css', '@fontsource-variable/atkinson-hyperlegible-next/wght.css', '@fontsource-variable/jetbrains-mono/wght.css', './src/styles/site.css', './src/styles/sky.css'],
      components: { PageTitle: './src/components/PageTitle.astro', Hero: './src/components/Hero.astro', Footer: './src/components/Footer.astro' },
      plugins: [starlightImageZoom(),
        ...(process.env.NO_LINKS ? [] : [starlightLinksValidator()])],
      head: [
        { tag: 'meta', attrs: { property: 'og:image', content: 'https://zcarecrow.github.io/bl4-weather-time-ultra/og.png' } },
        { tag: 'meta', attrs: { name: 'twitter:image', content: 'https://zcarecrow.github.io/bl4-weather-time-ultra/og.png' } },
        { tag: 'meta', attrs: { name: 'referrer', content: 'strict-origin-when-cross-origin' } },
      ],
      sidebar: [
        { label: 'Get started', translations: { de: 'Loslegen' }, items: [both('Install', 'Installieren', 'install'), both('Your first five minutes', 'Die ersten fünf Minuten', 'first-steps'), both('Downloads', 'Downloads', 'download')] },
        {
          label: 'What it can do', translations: { de: 'Was die Mod kann' }, items: [
            both('Weather', 'Wetter', 'weather'), both('Time of day', 'Tageszeit', 'time'), both('Weather stories', 'Wettergeschichten', 'stories'), both('Weather lottery', 'Wetterlotterie', 'lottery'),
            both('World logic', 'Weltlogik', 'world-logic'), both('Co-op: who sees what', 'Koop: Wer sieht was', 'co-op'),
          ],
        },
        { label: 'Using it', translations: { de: 'Bedienung' }, items: [both('The window', 'Das Fenster', 'window'), both('Keys and controller', 'Tasten und Controller', 'keys'), both('Settings and languages', 'Einstellungen und Sprachen', 'settings')] },
        { label: 'Good to know', translations: { de: 'Gut zu wissen' }, items: [both('Something does not work', 'Etwas geht nicht', 'help'), both('Is it safe?', 'Ist das sicher?', 'safety'), both('Remove it', 'Entfernen', 'remove')] },
      ],
      lastUpdated: false,
      credits: false,
    }),
    onlyFromHere(),
  ],
});
