import { createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const v = await createApi(event).get<{
		counts: Record<string, number>;
		queue: Record<string, any>[];
		history: Record<string, any>[];
		tenants: Record<string, any>[];
	}>(EP.admin.verifications);
	return { v };
};
