import { createApi, actionError } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

const PAGE_SIZE = 20;

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:read');
	const sp = event.url.searchParams;
	const pageNo = Math.max(1, Number(sp.get('page') || 1));
	const api = createApi(event);
	try {
		const list = await api.paged<Record<string, any>>(EP.kyb.cases, { search: sp.get('search') || undefined }, pageNo, PAGE_SIZE);
		return { items: list.items, total: list.total, pageNo, pageSize: PAGE_SIZE, error: null as string | null };
	} catch (e) {
		return { items: [], total: 0, pageNo, pageSize: PAGE_SIZE, error: actionError(e).message };
	}
};
