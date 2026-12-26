import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import { staticMarkdown } from '$lib/server/markdown';
import type { Actions, PageServerLoad } from './$types';

const KINDS = ['terms', 'privacy', 'cookies'] as const;

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const sp = event.url.searchParams;
	const kind = KINDS.find((k) => k === sp.get('kind')) ?? 'terms';
	const locale = sp.get('locale') === 'en' ? 'en' : 'fr';
	const api = createApi(event);
	const res = await api.get<{ current: any; history: any[] }>(`${EP.admin.contentLegal}?kind=${kind}&locale=${locale}`);
	const start = res.current ? { title: res.current.title, body: res.current.body, label: res.current.label ?? '' } : { ...staticMarkdown(locale, kind), label: '' };
	const view = sp.get('view');
	const viewed = view ? await api.safe(api.get<any>(EP.admin.contentLegalVersion(view)), null) : null;
	return { kind, locale, current: res.current, history: res.history, start: viewed ? { title: viewed.title, body: viewed.body, label: '' } : start, viewedVersion: viewed?.version ?? null };
};

export const actions: Actions = {
	save: async (event) => {
		requireSuperAdmin(event);
		const d = await event.request.formData();
		const body = {
			kind: String(d.get('kind')),
			locale: String(d.get('locale')),
			title: String(d.get('title') ?? '').trim(),
			body: String(d.get('body') ?? '').replace(/\r\n/g, '\n'),
			label: String(d.get('label') ?? '').trim() || null
		};
		if (body.title.length < 2 || body.body.trim().length < 10) return fail(400, { ok: false, message: 'Titre et contenu requis.' });
		try {
			const api = createApi(event);
			const { current } = await api.get<{ current: { title: string; body: string } | null }>(`${EP.admin.contentLegal}?kind=${body.kind}&locale=${body.locale}`);
			if (current && current.title === body.title && current.body === body.body) return fail(400, { ok: false, message: 'Aucune modification à publier.' });
			// Première modification : le texte d'origine du site est d'abord sauvegardé comme version 1.
			if (!current) {
				const original = staticMarkdown(body.locale === 'en' ? 'en' : 'fr', body.kind);
				await api.post(EP.admin.contentLegal, { kind: body.kind, locale: body.locale, ...original, label: 'Version d’origine' });
			}
			await api.post(EP.admin.contentLegal, body);
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
		return { ok: true };
	},
	restore: async (event) => {
		requireSuperAdmin(event);
		const id = String((await event.request.formData()).get('id') ?? '');
		try {
			await createApi(event).post(EP.admin.contentLegalRestore(id));
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
		return { ok: true };
	}
};
