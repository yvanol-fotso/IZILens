import { loadPricing } from '$lib/server/content';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async () => ({ pricing: (await loadPricing()).data });
