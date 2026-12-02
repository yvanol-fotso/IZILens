import { createApi, actionError } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const sp = event.url.searchParams;
	const page = Math.max(1, Number(sp.get('page') || 1));
	const api = createApi(event);
	const [orgs, stats] = await Promise.all([
		api.safe(api.list<any>(EP.org.list), []),
		api.safe(api.get<Record<string, any>>(EP.admin.livenessStats), null as Record<string, any> | null)
	]);
	try {
		const list = await api.paged<Record<string, any>>(EP.admin.livenessSessions, { status: sp.get('status') || undefined, search: sp.get('search') || undefined, organization_id: sp.get('organization_id') || undefined }, page, 20);
		return { list, stats, page, orgs: orgs.map((o: any) => ({ id: o.id, name: o.name })), error: null as string | null };
	} catch (e) {
		return { list: { items: [], total: 0 }, stats, page, orgs: [], error: actionError(e).message };
	}
};
