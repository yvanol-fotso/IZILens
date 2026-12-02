import { createApi, actionError } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

const PAGE_SIZE = 20;

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const sp = event.url.searchParams;
	const pageNo = Math.max(1, Number(sp.get('page') || 1));
	const api = createApi(event);
	try {
		const [list, stats] = await Promise.all([
			api.paged<Record<string, any>>(EP.admin.kybCases, { status: sp.get('status') || undefined, search: sp.get('search') || undefined }, pageNo, PAGE_SIZE),
			api.safe(api.get<Record<string, number>>(EP.admin.kybStats), null as Record<string, number> | null)
		]);
		const orgs = await api.safe(api.list<any>(EP.org.list), []);
		const orgNames = Object.fromEntries(orgs.map((o: any) => [o.id, o.name]));
		return { orgNames, items: list.items, total: list.total, pageNo, pageSize: PAGE_SIZE, stats, error: null as string | null };
	} catch (e) {
		return { orgNames: {} as Record<string, string>, items: [], total: 0, pageNo, pageSize: PAGE_SIZE, stats: null, error: actionError(e).message };
	}
};
