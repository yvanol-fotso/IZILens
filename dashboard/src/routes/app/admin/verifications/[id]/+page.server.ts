import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { KycCase } from '$lib/types';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const api = createApi(event);
	const kyc = await api.get<KycCase & Record<string, any>>(EP.admin.kycOne(event.params.id));
	const org = await api.safe(api.get<any>(EP.org.one(kyc.organization_id)), null);
	return { kyc, organization: org?.name ?? null };
};

async function decide(event: any, decision: 'approved' | 'rejected') {
	requireSuperAdmin(event);
	const reason = String((await event.request.formData()).get('reason') ?? '').trim();
	if (decision === 'rejected' && !reason) return fail(400, { error: 'Give the reason for the refusal.' });
	try {
		await createApi(event).post(EP.admin.kycDecision(event.params.id), { decision, reason: reason || null });
		return { ok: true };
	} catch (e) {
		return fail(400, { error: actionError(e).message });
	}
}

export const actions: Actions = {
	approve: (event) => decide(event, 'approved'),
	reject: (event) => decide(event, 'rejected'),
	request: async (event) => {
		requireSuperAdmin(event);
		const reason = String((await event.request.formData()).get('reason') ?? '').trim();
		if (reason.length < 5) return fail(400, { error: 'Describe the information expected (5 characters minimum).' });
		try {
			await createApi(event).post(EP.admin.kycRequestAction(event.params.id), { reason });
			return { ok: true };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	}
};
