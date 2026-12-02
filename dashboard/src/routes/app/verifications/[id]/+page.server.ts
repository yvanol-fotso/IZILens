import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { KycCase } from '$lib/types';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:read');
	const api = createApi(event);
	const [kyc, result] = await Promise.all([
		api.get<KycCase>(EP.kyc.one(event.params.id)),
		api.safe(api.get<Record<string, unknown>>(EP.kyc.result(event.params.id)), null as Record<string, unknown> | null)
	]);
	return { kyc, result };
};

export const actions: Actions = {
	/** Génère le lien de liveness (QR code + e-mail facultatif). Le lien n'est renvoyé qu'une fois. */
	liveness: async (event) => {
		// Le backend vérifie le rôle (admin, reviewer, intégration) et le module « liveness » de l'organisation.
		requirePermission(event, 'cases:read');
		const d = await event.request.formData();
		const email = String(d.get('email') ?? '').trim();
		// Le lien (et le QR code) reprend l'adresse sous laquelle le dashboard est ouvert, pour qu'un téléphone puisse
		// l'ouvrir (IP du réseau local, tunnel ou domaine). Sur localhost, on laisse LIVENESS_BASE_URL du backend.
		const local = ['localhost', '127.0.0.1', '[::1]'].includes(event.url.hostname);
		const base_url = local ? undefined : `${event.url.origin}/liveness`;
		try {
			const liveness = await createApi(event).post<{
				session_id: string;
				url: string;
				qr_svg?: string | null;
				expires_at: string;
				email_sent: boolean;
			}>(`/kyc/cases/${event.params.id}/liveness`, {
				language: event.locals.locale,
				...(email ? { email } : {}),
				...(base_url ? { base_url } : {})
			});
			return { liveness };
		} catch (e) {
			const err = actionError(e);
			return fail(err.status >= 400 && err.status < 600 ? err.status : 500, { livenessError: err.message });
		}
	}
};
