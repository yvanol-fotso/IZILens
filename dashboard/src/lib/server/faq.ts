import mkEn from '$lib/i18n/mk.en';
import mkFr from '$lib/i18n/mk.fr';
import type { Locale } from '$lib/i18n/locales';
import { backendJson } from '$lib/server/backend';
import { buildDoc } from '$lib/server/markdown';

export interface FaqGroup {
	title: string;
	items: { q: string; a: string; html: string }[];
}

/** Questions livrées avec le site : affichées tant que rien n'est publié depuis l'administration. */
export const builtinFaq = (locale: Locale) => (locale === 'en' ? mkEn : mkFr).faq.groups;

const item = (q: string, a: string) => ({ q, a, html: buildDoc(a, q, '').html });

export async function loadFaq(locale: Locale): Promise<FaqGroup[]> {
	try {
		const entries = await backendJson<{ title: string; body: string; category: string | null }[]>(`/public/content/faq?locale=${locale}`);
		if (Array.isArray(entries) && entries.length) {
			const groups = new Map<string, FaqGroup>();
			for (const e of entries) {
				const title = e.category ?? '';
				if (!groups.has(title)) groups.set(title, { title, items: [] });
				groups.get(title)!.items.push(item(e.title, e.body));
			}
			return [...groups.values()];
		}
	} catch {
		/* back-end indisponible : texte d'origine */
	}
	return builtinFaq(locale).map((g) => ({ title: g.title, items: g.items.map((f) => item(f.q, f.a)) }));
}
