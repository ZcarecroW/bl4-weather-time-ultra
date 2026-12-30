/** The symbols every picture on a page is made of: put into the page once. */
import { lands, weather } from './land.ts';

const figure = (x: number, y: number, s: number, more: string) => `<g transform="translate(${x} ${y}) scale(${s})">${more}</g>`;
/** Four who look at the sky. The first one has the mod: he holds a little clock. */
function crew(): string {
  const body = 'fill="var(--l3s)" stroke="var(--ink)" stroke-width="4.5" stroke-linejoin="round"';
  const rim = 'fill="none" stroke="var(--sc)" stroke-width="3" stroke-linecap="round" opacity=".85"';
  const scarf = (c: string) => `<path d="M-13 -66q14 9 27 0l-2 11q-12 7 -24 0z" fill="${c}" stroke="var(--ink)" stroke-width="3.5" stroke-linejoin="round"/>`;
  const host = `<path d="M-16 0L-12 -34L-19 -60L-6 -68L10 -68L20 -58L14 -34L18 0L7 0L2 -26L-5 0Z" ${body}/><path d="M18 -58L36 -84L43 -80L26 -46Z" ${body}/><circle cx="43" cy="-94" r="15" fill="#f2a92b" stroke="var(--ink)" stroke-width="4.5"/><path d="M43 -103V-94L50 -90" fill="none" stroke="var(--ink)" stroke-width="3.5" stroke-linecap="round"/><path d="M-13 -80q0 -17 15 -17t14 17q-1 13 -15 13t-14 -13z" ${body}/><path d="M-15 -84L-22 -96L-4 -97" ${body}/>${scarf('#f2a92b')}<path d="M-16 -58L-11 -34" ${rim}/>`;
  const big = `<path d="M-26 0L-22 -40L-32 -72L-14 -84L16 -84L32 -70L22 -40L26 0L9 0L3 -28L-6 0Z" ${body}/><path d="M-12 -96q0 -16 14 -16t13 16q0 12 -13 12t-14 -12z" ${body}/><path d="M32 -70L38 -30L28 -28L22 -52Z" ${body}/>${scarf('#33c7ad').replace(/-66/, '-84')}<path d="M-30 -70L-22 -42" ${rim}/>`;
  const slim = `<path d="M-13 0L-10 -36L-15 -62L-5 -70L8 -70L16 -60L11 -36L14 0L5 0L1 -28L-4 0Z" ${body}/><path d="M-12 -82q0 -16 13 -16t12 16q0 12 -12 12t-13 -12z" ${body}/><path d="M12 -88L30 -70L22 -62L9 -76Z" ${body}/><path d="M22 -50L58 -62" stroke="var(--ink)" stroke-width="8" stroke-linecap="round"/>${scarf('#a870fa')}`;
  const robot = `<path d="M-19 -14L-19 -44Q-19 -56 -6 -56H8Q20 -56 20 -44V-14Z" ${body}/><circle cx="1" cy="-6" r="12" ${body}/><circle cx="4" cy="-40" r="8" fill="#739ef2" stroke="var(--ink)" stroke-width="4"/><path d="M-8 -56L-14 -74M-14 -74h.1" stroke="var(--ink)" stroke-width="5" stroke-linecap="round"/>`;
  return figure(800, 826, 1.35, host) + figure(640, 832, 1.3, big) + figure(930, 832, 1.3, slim) + figure(1030, 842, 1.3, robot);
}

export function symbols(regions: string[] = ['grass', 'snow', 'desert', 'crater', 'prison'], withCrew = true): string {
  const land = lands(), sky = weather();
  const symbol = (id: string, content: string, cut = 'visible') => `<symbol id="sk-${id}" viewBox="0 0 1600 900" overflow="${cut}">${content}</symbol>`;
  const sun = '<g fill="var(--sc)"><circle r="380" opacity=".07"/><circle r="240" opacity=".09"/><circle r="140" opacity=".13"/><circle r="94" opacity=".22"/></g><circle r="66" fill="var(--sc)" stroke="var(--ink)" stroke-width="5"/><circle r="60" fill="#05060f" opacity="var(--sd)"/>';
  const moon = '<g fill="var(--mc)"><circle r="230" opacity=".05"/><circle r="140" opacity=".08"/><circle r="86" opacity=".16"/></g><circle r="58" fill="var(--mc)" stroke="var(--ink)" stroke-width="4.5"/><path d="M-34 -34q22 -18 44 -8q-30 10 -34 34t18 48q-34 -6 -40 -34t12 -40zM14 12a11 11 0 1 0 22 0a11 11 0 1 0 -22 0M2 -22a7 7 0 1 0 14 0a7 7 0 1 0 -14 0M-2 38a6 6 0 1 0 12 0a6 6 0 1 0 -12 0" fill="var(--ink)" opacity=".2"/>';
  return `<svg width="0" height="0" class="sk-defs" aria-hidden="true" focusable="false"><defs>`
    + regions.map((region) => symbol(`land-${region}`, land[region], 'hidden')).join('') + (regions.includes('grass') ? `<symbol id="sk-land-home" viewBox="0 0 1600 900" overflow="visible"><use href="#sk-land-grass"/></symbol>` : '')
    + Object.entries(sky).map(([id, content]) => symbol(id, content)).join('')
    + `<g id="sk-sun">${sun}</g><g id="sk-moon">${moon}</g>` + (withCrew ? symbol('crew', crew()) : '') + '</defs></svg>';
}
