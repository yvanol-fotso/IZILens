import { requirePermission } from '$lib/server/guards';
import { loadSessions } from '$lib/server/liveness';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:read');
	return loadSessions(event, 'biometrics');
};
