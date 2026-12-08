import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP, EPX } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

const MAX = 8 * 1024 * 1024;

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'keys:manage');
	const api = createApi(event);
	const keys = await api.get<{ sandbox: Record<string, any> | null; live: Record<string, any> | null; live_status: string; plan_code: string | null; credits_balance: number }>(EP.apiKeys.overview);
	const credits = await api.safe(api.get<Record<string, any>>(EPX.credits.overview), null as Record<string, any> | null);
	const locale = event.locals.locale === 'en' ? 'en' : 'fr';
	const cov = await api.safe(api.get<{ supported?: Record<string, any>[] }>('/kyc/coverage'), { supported: [] });
	const documents = (cov?.supported ?? []).map((c) => ({ value: `${c.country_code}:${c.document_type}`, label: `${c.country_code} · ${locale === 'en' ? c.label_en : c.label_fr}` }));
	return { keys, credits, documents };
};

function originBase(url: URL): string | undefined {
	return ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) ? undefined : `${url.origin}/liveness`;
}

export const actions: Actions = {
	/** Go-live, étape 1 : l'organisation dépose sa propre pièce (validée ensuite par Kafintech). */
	identity: async (event) => {
		requirePermission(event, 'keys:manage');
		const d = await event.request.formData();
		const front = d.get('front');
		const back = d.get('back');
		const [country, documentType] = String(d.get('document') ?? '').split(':');
		if (!(front instanceof File) || !front.size) return fail(400, { error: 'Le recto est obligatoire.' });
		if (front.size > MAX || (back instanceof File && back.size > MAX)) return fail(413, { error: 'Image trop lourde (8 Mo maximum).' });
		const out = new FormData();
		out.set('country_code', country);
		out.set('document_type', documentType);
		out.set('language', event.locals.locale === 'en' ? 'en' : 'fr');
		out.set('front', front, front.name);
		if (back instanceof File && back.size) out.set('back', back, back.name);
		try {
			await createApi(event).postForm(EPX.credits.identity, out);
			return { ok: 'identity' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	},
	link: async (event) => {
		requirePermission(event, 'keys:manage');
		const d = await event.request.formData();
		const caseId = String(d.get('case_id') ?? '');
		const email = String(d.get('email') ?? '').trim();
		const base_url = originBase(event.url);
		try {
			const link = await createApi(event).post<Record<string, any>>(EP.liveness.start(caseId), { language: event.locals.locale, ...(email ? { email } : {}), ...(base_url ? { base_url } : {}) });
			return { mode: 'link', caseId, link };
		} catch (e) {
			return fail(400, { mode: 'link', caseId, error: actionError(e).message });
		}
	},
	video: async (event) => {
		requirePermission(event, 'keys:manage');
		const d = await event.request.formData();
		const caseId = String(d.get('case_id') ?? '');
		const video = d.get('video');
		const video2 = d.get('video_2');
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
	},
	/** Remplace une clé (en cas de fuite). La clé sandbox reste sinon toujours copiable. */
	rotate: async (event) => {
		requirePermission(event, 'keys:manage');
		const env = String((await event.request.formData()).get('environment')) === 'production' ? 'production' : 'sandbox';
		try {
			await createApi(event).post(EP.apiKeys.rotate(env));
			return { ok: 'rotated' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	}
};
