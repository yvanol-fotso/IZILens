import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP, EPX } from '$lib/server/endpoints';
import type { Actions, PageServerLoad } from './$types';

const MAX = 8 * 1024 * 1024;

/** Facturation de l'organisation : abonnement, consommation du mois et factures émises (données réelles). */
export const load: PageServerLoad = async (event) => {
	const api = createApi(event);
	const subscription = await api.safe(api.get<Record<string, any>>(EPX.billing.subscription), null as Record<string, any> | null);
	const consumption = await api.safe(api.get<Record<string, any>>(EPX.billing.consumption), null as Record<string, any> | null);
	let invoices: Record<string, any>[] = [];
	let error: string | null = null;
	try {
		invoices = (await api.paged<Record<string, any>>(EPX.billing.invoices, {}, 1, 50)).items;
	} catch (e) {
		error = actionError(e).message;
	}
	const credits = await api.safe(api.get<Record<string, any>>(EPX.credits.overview), null as Record<string, any> | null);
	const plans = await api.safe(api.get<Record<string, any>[]>(EPX.credits.plans), [] as Record<string, any>[]);
	const locale = event.locals.locale === 'en' ? 'en' : 'fr';
	const cov = await api.safe(api.get<{ supported?: Record<string, any>[] }>('/kyc/coverage'), { supported: [] });
	const documents = (cov?.supported ?? []).map((c) => ({ value: `${c.country_code}:${c.document_type}`, label: `${c.country_code} · ${locale === 'en' ? c.label_en : c.label_fr}` }));
	return { subscription, consumption, invoices, error, credits, plans, documents };
};

function originBase(url: URL): string | undefined {
	return ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) ? undefined : `${url.origin}/liveness`;
}

export const actions: Actions = {
	/** Go-live, étape 1 : le client dépose sa propre pièce (validée ensuite par Kafintech). */
	identity: async (event) => {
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
	/** Go-live, étape 3 : valider un forfait (crédits + clé Live). */
	subscribe: async (event) => {
		const plan_code = String((await event.request.formData()).get('plan_code') ?? '');
		try {
			await createApi(event).post(EPX.credits.subscribe, { plan_code });
			return { ok: 'subscribed' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	},
	link: async (event) => {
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
	}
};
