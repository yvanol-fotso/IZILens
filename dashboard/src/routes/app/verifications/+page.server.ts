import { createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { KycCase } from '$lib/types';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:read');
	const api = createApi(event);
	const page = Math.max(1, Number(event.url.searchParams.get('page') || 1));
	const cases = await api.paged<KycCase>(EP.kyc.cases, {}, page, 15);
	cases.items.sort((a, b) => b.created_at.localeCompare(a.created_at));
	return { cases };
};
