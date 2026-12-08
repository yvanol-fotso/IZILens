import { loadLegal } from '$lib/server/content';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ locals }) => ({ doc: await loadLegal(locals.locale, 'cookies') });
