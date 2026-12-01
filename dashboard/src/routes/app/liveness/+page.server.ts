import { fail } from '@sveltejs/kit';
import type { EligibleCase } from '$lib/components/liveness';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import { loadSessions } from '$lib/server/liveness';
import type { Actions, PageServerLoad } from './$types';

/** Dossiers dont le document est lu et qui peuvent recevoir un liveness (en cours ou en revue). */
async function eligibleCases(event: Parameters<PageServerLoad>[0]): Promise<EligibleCase[]> {
	const api = createApi(event);
	const [inProgress, review] = await Promise.all(
		['in_progress', 'manual_review'].map((status) =>
			api.safe(api.list<EligibleCase>(EP.kyc.cases, { status, page_size: 100 }), [] as EligibleCase[])
		)
	);
	return [...inProgress, ...review].sort((a, b) => b.created_at.localeCompare(a.created_at));
}

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:read');
	const [board, cases] = await Promise.all([loadSessions(event, 'liveness'), eligibleCases(event)]);
	return { ...board, cases, selected: event.url.searchParams.get('case') ?? '' };
};

function originBase(url: URL): string | undefined {
	return ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) ? undefined : `${url.origin}/liveness`;
}

export const actions: Actions = {
	/** Lien + QR code (+ e-mail facultatif). Le lien suit l'adresse du dashboard pour être ouvrable sur téléphone. */
	link: async (event) => {
		requirePermission(event, 'cases:read');
		const d = await event.request.formData();
		const caseId = String(d.get('case_id') ?? '');
		const email = String(d.get('email') ?? '').trim();
		if (!caseId) return fail(400, { mode: 'link', error: 'Choisissez un dossier.' });
		const base_url = originBase(event.url);
		try {
			const link = await createApi(event).post<Record<string, any>>(EP.liveness.start(caseId), {
				language: event.locals.locale,
				...(email ? { email } : {}),
				...(base_url ? { base_url } : {})
			});
			return { mode: 'link', caseId, link };
		} catch (e) {
			return fail(400, { mode: 'link', caseId, error: actionError(e).message });
		}
	},

	/** Vidéo(s) déposée(s) : analyse immédiate (rotation de la tête, un seul visage, comparaison au document). */
	video: async (event) => {
		requirePermission(event, 'cases:read');
		const d = await event.request.formData();
		const caseId = String(d.get('case_id') ?? '');
		const video = d.get('video');
		const video2 = d.get('video_2');
		if (!caseId) return fail(400, { mode: 'video', error: 'Choisissez un dossier.' });
		if (!(video instanceof File) || !video.size) return fail(400, { mode: 'video', caseId, error: 'Ajoutez une vidéo.' });
		const body = new FormData();
		body.append('video', video, video.name || 'video.mp4');
		if (video2 instanceof File && video2.size) body.append('video_2', video2, video2.name || 'video-2.mp4');
		try {
			const result = await createApi(event).postForm<Record<string, any>>(EP.liveness.video(caseId), body);
			return { mode: 'video', caseId, video: result };
		} catch (e) {
			return fail(400, { mode: 'video', caseId, error: actionError(e).message });
		}
	}
};
