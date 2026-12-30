import raw from '../data/mod.json';
import type { Region, Sky } from './sky.ts';

export type Lang = 'en' | 'de';
export type Said = Record<Lang, string>;
export interface Look { id: string; group: string; who: 'all' | 'file' | 'dlc'; name: Said; about: Said; sky: Sky; region?: Region; home?: Region[]; hour?: number }
export interface Story { id: string; theme: string; name: Said; say: Said; moves: boolean; hours: [number, number] | null; climates: string[]; beats: Record<string, { looks: [string, number][]; next: [string, number][]; time: string }> }
interface Mod {
  languages: string[]; looks: Look[]; groups: { id: string; name: Said; about: Said }[]; stories: Story[]; themes: { id: string; name: Said; about: Said }[];
  moments: { id: string; hour: number; name: Said }[]; loops: { id: string; from: number; to: number; speed: number; name: Said }[];
  mixes: { id: string; tickets: Record<string, number>; name: Said; about: Said }[]; regions: Record<'grass' | 'snow' | 'desert' | 'crater', Said>;
}
export const mod = raw as unknown as Mod;
export const look = (id: string): Look => {
  const found = mod.looks.find((one) => one.id === id);
  if (!found) throw new Error(`there is no weather "${id}" in the mod`);
  return found;
};

/** A place and an hour that suit a weather: the picture on its card. */
const AT_NIGHT = /aurora|moon|star|night|nebula|deep_space|comet|siren|vault_light|ink_sky|solar_storm|ultraviolet|horror/;
export function setting(one: Look): { sky: Sky; hour: number; region: Region } {
  const region = one.region ?? one.home?.[0] ?? (['grass', 'desert', 'snow'] as const)[one.id.length % 3];
  const hour = one.hour ?? (AT_NIGHT.test(one.id) ? 22.6 : /golden|indian|western|heat|red_giant|vaporwave|copper/.test(one.id) ? 18.2 : [9.5, 11, 14.5, 16][one.id.length % 4]);
  return { sky: one.sky, hour, region };
}

export const base = import.meta.env.BASE_URL.replace(/\/$/, '');
export const link = (path: string, lang: Lang) => `${base}/${lang === 'de' ? 'de/' : ''}${path}`;
export const langOf = (locals: App.Locals): Lang => (locals.starlightRoute?.locale === 'de' ? 'de' : 'en');
