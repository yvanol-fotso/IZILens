import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const item = await createApi(event).get<Record<string, any>>(EP.admin.kybOne(event.params.id));
	return { item };
};

export const actions: Actions = {
	approve: async (event) => {
		requireSuperAdmin(event);
		const d = await event.request.formData();
		const reason = String(d.get('reason') ?? '').trim();
		try {
			await createApi(event).post(EP.admin.kybDecision(event.params.id), { decision: 'approved', reason: reason || null });
			return { ok: 'decided' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	},
	reject: async (event) => {
		requireSuperAdmin(event);
		const d = await event.request.formData();
		const reason = String(d.get('reason') ?? '').trim();
		if (!reason) return fail(400, { error: 'Indiquez le motif du refus.' });
		try {
			await createApi(event).post(EP.admin.kybDecision(event.params.id), { decision: 'rejected', reason });
			return { ok: 'decided' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	},
	info: async (event) => {
		requireSuperAdmin(event);
		const d = await event.request.formData();
		const message = String(d.get('reason') ?? '').trim();
		if (message.length < 3) return fail(400, { error: 'Précisez le complément attendu.' });
		try {
			await createApi(event).post(EP.admin.kybRequestInfo(event.params.id), { message });
			return { ok: 'info' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	}
};
