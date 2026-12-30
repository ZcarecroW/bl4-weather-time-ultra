import type { APIRoute } from 'astro';
import { mod, setting, type Lang } from '../lib/data.ts';
/** The weathers for the living pictures: everything the browser needs, nothing else. */
export const GET: APIRoute = () => new Response(JSON.stringify(mod.looks.map((one) => ({ id: one.id, name: one.name satisfies Record<Lang, string>, about: one.about, who: one.who, ...setting(one) }))), { headers: { 'Content-Type': 'application/json' } });
