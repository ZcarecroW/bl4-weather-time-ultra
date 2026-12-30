/** One picture of a sky as HTML: used on the cards while the site is built, and by the living stage as its first picture. */
import { paint, styleOf, css, type Region, type Sky } from './sky.ts';

export interface Scene { sky: Sky; hour: number; region?: Region; crew?: boolean; wide?: boolean }

// sun and moon are plain shapes, everything else a symbol as large as one picture: without a size it would fill a wide one and slip
const use = (id: string, more = '') => `<use href="#sk-${id}"${id === 'sun' || id === 'moon' ? '' : ' width="1600" height="900"'}${more}/>`;
/** A wide picture goes on to the right with its mirror image: at the seam nobody sees where one ends. */
const both = (id: string, more: string, wide: boolean) => use(id, more) + (wide ? `<g transform="translate(3199 0) scale(-1 1)">${use(id, more)}</g>` : '');

/** The things on the sky, the land, and what turns on it. Colours and places come as CSS variables from the element around them. */
export function layers(region: Region, heavy: boolean, crew = false, wide = false): { far: string; land: string; front: string; spin: string } {
  const [stretch, shift] = wide ? [' transform="scale(1.65 1)"', ' transform="translate(430 0)"'] : ['', ''];
  return {
    far: both('stars', ' class="sk-stars"', wide) + `<g${stretch}>${use('aurora', ' class="sk-aurora"')}</g>` + use('moon', ' class="sk-moon"') + use('sun', ' class="sk-sun"')
      + both(heavy ? 'overcast' : 'clouds', ' class="sk-clouds"', wide) + `<g${shift}>${use('bolt', ' class="sk-bolt"')}</g>`,
    land: both(`land-${region}`, ' class="sk-land"', wide),
    front: (crew ? `<g${shift}>${use('crew', ' class="sk-crew"')}</g>` : '') + '<rect class="sk-front" x="-10" y="-10" width="3220" height="920" fill="var(--fog)"/>',
    spin: region === 'grass' || region === 'home' ? both('rotors', ' class="sk-rotors"', wide) : '',
  };
}

export function still({ sky, hour, region = 'grass', crew, wide = false }: Scene, living = false): { style: string; svg: string } {
  const { vars, falls } = paint(sky, hour, region);
  const falling = falls.map(({ kind, amount, colour }) => both(kind, ` class="sk-fall sk-${kind}" style="--p:${css(colour)};opacity:${Math.min(1, 0.35 + amount * 0.6).toFixed(2)}"`, wide)).join('');
  const { far, land, front, spin } = layers(region, sky.c > 0.7, crew, wide);
  const svg = (name: string, content: string) => `<svg viewBox="0 0 ${wide ? 2640 : 1600} 900" preserveAspectRatio="xMidYMax slice" aria-hidden="true" focusable="false" class="${name}${wide ? ' wide' : ''}">${content}</svg>`;
  // the living picture lies in three sheets: a browser then only paints the one on which something moves
  return { style: styleOf(vars), svg: living ? svg('far', far) + svg('near', land + front) + svg('spin', spin + falling) : svg('all', far + land + spin + front + falling) };
}
