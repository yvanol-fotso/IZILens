import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { builtinFaq } from '$lib/server/faq';
import { requireSuperAdmin } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

type Entry = { id: string; title: string; category: string | null; status: string; position: number; body?: string };

const localeOf = (v: unknown) => (v === 'en' ? 'en' : 'fr');
const slugify = (s: string) =>
	s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '').slice(0, 90).replace(/-$/, '') || 'question';

const listPath = (locale: string) => `${EP.admin.cms}?kind=faq&locale=${locale}&page_size=200`;

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const locale = localeOf(event.url.searchParams.get('locale'));
	const api = createApi(event);
	const { items } = await api.get<{ items: Entry[] }>(listPath(locale));
	const id = event.url.searchParams.get('id');
	const current = id ? await api.safe(api.get<Entry>(EP.admin.cmsOne(id)), null) : null;
	return { locale, items, current, builtinCount: builtinFaq(locale).reduce((n, g) => n + g.items.length, 0) };
};

/** Copie les questions d'origine du site dans la base et les publie (les doublons sont ignorés). */
async function importBuiltin(api: ReturnType<typeof createApi>, locale: 'fr' | 'en') {
	const { items } = await api.get<{ items: Entry[] }>(listPath(locale));
	const known = new Set(items.map((i) => i.title));
	let position = 0;
	for (const group of builtinFaq(locale)) {
		for (const f of group.items) {
			position += 10;
			if (known.has(f.q)) continue;
			const entry = await api.post<Entry>(EP.admin.cms, { kind: 'faq', locale, slug: slugify(f.q), title: f.q, body: f.a, category: group.title, position });
			await api.post(EP.admin.cmsPublish(entry.id));
		}
	}
}

export const actions: Actions = {
	import: async (event) => {
		requireSuperAdmin(event);
		const locale = localeOf((await event.request.formData()).get('locale'));
		try {
			await importBuiltin(createApi(event), locale);
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
		return { ok: true };
	},
	save: async (event) => {
		requireSuperAdmin(event);
		const d = await event.request.formData();
		const locale = localeOf(d.get('locale'));
		const id = String(d.get('id') ?? '');
		const fields = {
			title: String(d.get('title') ?? '').trim(),
			body: String(d.get('body') ?? '').replace(/\r\n/g, '\n').trim(),
			category: String(d.get('category') ?? '').trim(),
			position: Math.min(10000, Math.max(0, Math.round(Number(d.get('position')) || 0)))
		};
		if (fields.title.length < 2 || !fields.body) return fail(400, { ok: false, message: locale === 'en' ? 'Question and answer are required.' : 'La question et la réponse sont requises.' });
		const published = d.get('published') === 'on';
		const api = createApi(event);
		try {
			let entryId = id;
			if (id) await api.patch(EP.admin.cmsOne(id), fields);
			else {
				// Première question : on reprend d'abord celles du site, sinon elles disparaîtraient de la page publique.
				const { items } = await api.get<{ items: Entry[] }>(listPath(locale));
				if (!items.length) await importBuiltin(api, locale);
				const slug = `${slugify(fields.title)}-${crypto.randomUUID().slice(0, 6)}`;
				entryId = (await api.post<Entry>(EP.admin.cms, { kind: 'faq', locale, slug, ...fields })).id;
			}
			await api.post(published ? EP.admin.cmsPublish(entryId) : EP.admin.cmsUnpublish(entryId));
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
		return { ok: true };
	},
	delete: async (event) => {
		requireSuperAdmin(event);
		const id = String((await event.request.formData()).get('id') ?? '');
		try {
			await createApi(event).del(EP.admin.cmsOne(id));
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
		return { ok: true };
	}
};
