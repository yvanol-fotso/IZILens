import { createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

/** Fonctionnalité développée mais verrouillée : voir lib/config/features.ts (adminNotifications). */
export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	return { feed: await createApi(event).get<{ total: number; items: Record<string, any>[] }>(EP.admin.notifications) };
};
