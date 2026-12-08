import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const org = await createApi(event).get<Record<string, any>>(EP.admin.organization(event.params.id));
	return { org, adminEmail: event.locals.user?.email ?? '' };
};

/** Suspension / réactivation : le serveur exige aussi l'e-mail de l'administrateur (le modal n'est pas la seule barrière). */
async function change(event: any, kind: 'suspend' | 'reactivate') {
	requireSuperAdmin(event);
	const d = await event.request.formData();
	const confirm_email = String(d.get('confirm_email') ?? '').trim();
	const reason = String(d.get('reason') ?? '').trim();
	if (!confirm_email) return fail(400, { ok: false, message: 'Saisissez votre adresse e-mail pour confirmer.' });
	try {
		await createApi(event).post(kind === 'suspend' ? EP.admin.suspend(event.params.id) : EP.admin.reactivate(event.params.id), {
			confirm_email,
			...(reason ? { reason } : {})
		});
	} catch (e) {
		return fail(400, { ok: false, message: actionError(e).message });
	}
	return { ok: true };
}

export const actions: Actions = {
	suspend: (event) => change(event, 'suspend'),
	reactivate: (event) => change(event, 'reactivate')
};
