import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP, EPX } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { ApiKey } from '$lib/types';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'keys:manage');
	const api = createApi(event);
	const credits = await api.safe(api.get<Record<string, any>>(EPX.credits.overview), null as Record<string, any> | null);
	return { keys: await api.list<ApiKey>(EP.apiKeys.list), credits };
};

export const actions: Actions = {
	create: async (event) => {
		requirePermission(event, 'keys:manage');
		const d = await event.request.formData();
		const name = String(d.get('name') ?? '').trim();
		const environment = d.get('environment') === 'production' ? 'production' : 'sandbox';
		if (!name) return fail(400, { ok: false, message: 'auth.errors.required' });
		try {
			const created = await createApi(event).post<{ key?: string; api_key?: string; secret?: string }>(EP.apiKeys.list, { name, environment });
			// La clé en clair n'existe QU'ICI : elle est renvoyée une seule fois à la page, jamais stockée.
			return { ok: true, created: { name, key: created.key ?? created.api_key ?? created.secret ?? '' } };
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
	},
	revoke: async (event) => {
		requirePermission(event, 'keys:manage');
		const id = String((await event.request.formData()).get('id'));
		try {
			await createApi(event).del(EP.apiKeys.one(id));
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
		return { ok: true, revoked: true };
	}
};
