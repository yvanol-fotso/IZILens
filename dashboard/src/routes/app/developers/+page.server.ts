import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { backendRequest } from '$lib/server/backend';
import { publicApiUrl } from '$lib/server/public-url';
import { EP, EPX } from '$lib/server/endpoints';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const res = await backendRequest(EP.health).catch(() => null);
	const api = createApi(event);
	const hooks = await api.safe(api.get<Record<string, any>[]>(EP.webhooks.list), [] as Record<string, any>[]);
	const open = event.url.searchParams.get('deliveries');
	const deliveries = open ? await api.safe(api.get<Record<string, any>[]>(EP.webhooks.deliveries(open)), []) : [];
	const credits = await api.safe(api.get<Record<string, any>>(EPX.credits.overview), null as Record<string, any> | null);
	const cov = await api.safe(api.get<{ supported?: Record<string, any>[] }>('/kyc/coverage'), { supported: [] });
	return { credits, coverage: cov?.supported ?? [], healthy: !!res?.ok, apiBase: publicApiUrl(event.url), origin: event.url.origin, hooks, deliveries, open };
};

export const actions: Actions = {
	create: async (event) => {
		const d = await event.request.formData();
		const url = String(d.get('url') ?? '').trim();
		const description = String(d.get('description') ?? '').trim();
		const events = d.getAll('events').map(String);
		if (!url.startsWith('https://') && !url.startsWith('http://')) return fail(400, { error: 'L’adresse doit commencer par https://' });
		try {
			const created = await createApi(event).post<{ secret: string; url: string }>(EP.webhooks.list, { url, description: description || null, events: events.length ? events : ['*'] });
			return { created: { url: created.url, secret: created.secret } };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	},
	remove: async (event) => {
		const id = String((await event.request.formData()).get('id') ?? '');
		try {
			await createApi(event).del(EP.webhooks.one(id));
			return { removed: true };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	}
};
