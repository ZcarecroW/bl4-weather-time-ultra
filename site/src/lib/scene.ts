/** One picture of a sky as HTML: used on the cards while the site is built, and by the living stage as its first picture. */
import { paint, styleOf, css, type Region, type Sky } from './sky.ts';

export interface Scene { sky: Sky; hour: number; region?: Region; crew?: boolean; wide?: boolean }

// sun and moon are plain shapes, everything else a symbol as large as one picture: without a size it would fill a wide one and slip
const use = (id: string, more = '') => `<use href="#sk-${id}"${id === 'sun' || id === 'moon' ? '' : ' width="1600" height="900"'}${more}/>`;
/** A wide picture goes on to the right with its mirror image: at the seam nobody sees where one ends. */
const both = (id: string, more: string, wide: boolean) => use(id, more) + (wide ? `<g transform="translate(3199 0) scale(-1 1)">${use(id, more)}</g>` : '');

/** The things on the sky and the land. Colours and places come as CSS variables from the element around it. */
export function layers(region: Region, heavy: boolean, crew = false, wide = false): string {
  const [stretch, shift] = wide ? [' transform="scale(1.65 1)"', ' transform="translate(430 0)"'] : ['', ''];
  return both('stars', ' class="sk-stars"', wide) + `<g${stretch}>${use('aurora', ' class="sk-aurora"')}</g>` + use('moon', ' class="sk-moon"') + use('sun', ' class="sk-sun"')
    + both(heavy ? 'overcast' : 'clouds', ' class="sk-clouds"', wide) + `<g${shift}>${use('bolt', ' class="sk-bolt"')}</g>` + both(`land-${region}`, ' class="sk-land"', wide)
    + (crew ? `<g${shift}>${use('crew', ' class="sk-crew"')}</g>` : '') + '<rect class="sk-front" x="-10" y="-10" width="3220" height="920" fill="var(--fog)"/>';
}

export function still({ sky, hour, region = 'grass', crew, wide = false }: Scene): { style: string; svg: string } {
  const { vars, falls } = paint(sky, hour, region);
  const falling = falls.map(({ kind, amount, colour }) => both(kind, ` class="sk-fall sk-${kind}" style="--p:${css(colour)};opacity:${Math.min(1, 0.35 + amount * 0.6).toFixed(2)}"`, wide)).join('');
  return {
    style: styleOf(vars),
    svg: `<svg viewBox="0 0 ${wide ? 2640 : 1600} 900" preserveAspectRatio="xMidYMax slice" aria-hidden="true" focusable="false"${wide ? ' class="wide"' : ''}>${layers(region, sky.c > 0.7, crew, wide)}${falling}</svg>`,
  };
}
