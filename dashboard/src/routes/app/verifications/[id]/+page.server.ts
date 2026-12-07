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

function originBase(url: URL): string | undefined {
	return ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) ? undefined : `${url.origin}/liveness`;
}

export const actions: Actions = {
	/** Le client valide ou refuse les identités de ses propres clients (comparaison photo / vidéo / document). */
	decide: async (event) => {
		requirePermission(event, 'cases:decide');
		const d = await event.request.formData();
		const decision = String(d.get('decision'));
		const reason = String(d.get('reason') ?? '').trim();
		if (!['approved', 'rejected'].includes(decision)) return fail(400, { ok: false, message: 'errors.generic' });
		if (decision === 'rejected' && !reason) return fail(400, { ok: false, message: 'verifications.detail.reasonRequired' });
		try {
			await createApi(event).post(EP.kyc.decision(event.params.id), { decision, reason });
		} catch (e) {
			const err = actionError(e);
			return fail(err.status === 409 ? 409 : 400, { ok: false, message: err.status === 409 ? 'verifications.detail.alreadyDecided' : err.message });
		}
		return { ok: true };
	},

	/** Liveness par lien / QR code. */
	link: async (event) => {
		requirePermission(event, 'cases:read');
		const d = await event.request.formData();
		const email = String(d.get('email') ?? '').trim();
		const base_url = originBase(event.url);
		try {
			const link = await createApi(event).post<Record<string, any>>(EP.liveness.start(event.params.id), {
				language: event.locals.locale,
				...(email ? { email } : {}),
				...(base_url ? { base_url } : {})
			});
			return { mode: 'link', caseId: event.params.id, link };
		} catch (e) {
			return fail(400, { mode: 'link', caseId: event.params.id, error: actionError(e).message });
		}
	},

	/** Liveness par vidéo(s) déposée(s). */
	video: async (event) => {
		requirePermission(event, 'cases:read');
		const d = await event.request.formData();
		const video = d.get('video');
		const video2 = d.get('video_2');
		if (!(video instanceof File) || !video.size) return fail(400, { mode: 'video', caseId: event.params.id, error: 'Ajoutez une vidéo.' });
		const body = new FormData();
		body.append('video', video, video.name || 'video.mp4');
		if (video2 instanceof File && video2.size) body.append('video_2', video2, video2.name || 'video-2.mp4');
		try {
			const result = await createApi(event).postForm<Record<string, any>>(EP.liveness.video(event.params.id), body);
			return { mode: 'video', caseId: event.params.id, video: result };
		} catch (e) {
			return fail(400, { mode: 'video', caseId: event.params.id, error: actionError(e).message });
		}
	},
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
