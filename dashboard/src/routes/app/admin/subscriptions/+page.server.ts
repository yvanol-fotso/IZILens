import { createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	return { data: await createApi(event).get<{ items: Record<string, any>[]; by_plan: Record<string, number>; subscribed: number; total: number }>(EP.admin.subscriptions) };
};
