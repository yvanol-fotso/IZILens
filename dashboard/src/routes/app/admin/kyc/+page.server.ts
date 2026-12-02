import { createApi, actionError } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

const PAGE_SIZE = 20;

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const sp = event.url.searchParams;
	const page = Math.max(1, Number(sp.get('page') || 1));
	const api = createApi(event);
	const orgs = await api.safe(api.list<any>(EP.org.list), []);
	try {
		const cases = await api.paged<Record<string, any>>(
			EP.admin.kycCases,
			{ status: sp.get('status') || undefined, reference: sp.get('search') || undefined, organization_id: sp.get('organization_id') || undefined },
			page,
			PAGE_SIZE
		);
		return { cases, page, pageSize: PAGE_SIZE, orgs: orgs.map((o: any) => ({ id: o.id, name: o.name })), error: null as string | null };
	} catch (e) {
		return { cases: { items: [], total: 0 }, page, pageSize: PAGE_SIZE, orgs: [], error: actionError(e).message };
	}
};
