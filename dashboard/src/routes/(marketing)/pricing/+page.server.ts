import { loadPricing } from '$lib/server/content';
import type { PageServerLoad } from './$types';

/** Même grille que celle de la facturation de l'application : une seule source (Admin → Tarifs). */
export const load: PageServerLoad = async () => ({ pricing: (await loadPricing()).data });
