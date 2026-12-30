import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader, i18nLoader } from '@astrojs/starlight/loaders';
import { docsSchema, i18nSchema } from '@astrojs/starlight/schema';

export const collections = {
  i18n: defineCollection({ loader: i18nLoader(), schema: i18nSchema() }),
  docs: defineCollection({
    loader: docsLoader(),
    schema: docsSchema({ extend: z.object({
      /** The sky above the title of a page. */
      sky: z.object({ look: z.string(), hour: z.number().optional(), region: z.enum(['grass', 'snow', 'desert', 'crater', 'prison', 'home']).optional() }).optional(),
      lead: z.string().optional(),
      /** The page shows more skies than the one above its title. */
      skies: z.boolean().optional(),
    }) }),
  }),
};
