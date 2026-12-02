import { createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { AuditLog } from '$lib/types';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const sp = event.url.searchParams;
	const page = Math.max(1, Number(sp.get('page') || 1));
	const logs = await createApi(event).paged<AuditLog>(EP.admin.audit, { action: sp.get('action') || undefined }, page, 50);
	return { logs, page, action: sp.get('action') ?? '' };
};
