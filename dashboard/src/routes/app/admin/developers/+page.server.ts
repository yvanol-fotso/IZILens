import { createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const api = createApi(event);
	const [usage, requests] = await Promise.all([
		api.get<{ items: Record<string, any>[]; totals: Record<string, number> }>(EP.admin.developersUsage),
		api.safe(api.list<Record<string, any>>(EP.admin.accessRequests, { status: 'pending' }), [])
	]);
	return { usage, requests };
};
