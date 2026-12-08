import { backendJson } from '$lib/server/backend';
import { DEFAULT_PRICING_GRID } from '$lib/config/pricing';
import type { Locale } from '$lib/i18n/locales';
import { buildDoc, loadDoc, type LegalDoc } from '$lib/server/markdown';

/** Grille tarifaire en vigueur (source unique : base de données, modifiable par Kafintech) ; repli sur la grille d'origine. */
export async function loadPricing(): Promise<{ version: number; data: typeof DEFAULT_PRICING_GRID }> {
	try {
		const r = await backendJson<{ version: number; data: typeof DEFAULT_PRICING_GRID }>('/public/pricing');
		if (r?.data?.plans) return r;
	} catch {
		/* backend indisponible : grille d'origine */
	}
	return { version: 0, data: DEFAULT_PRICING_GRID };
}

/** Document légal : version publiée par Kafintech si elle existe, sinon texte d'origine du dépôt (src/content). */
export async function loadLegal(locale: Locale, kind: 'terms' | 'privacy' | 'cookies'): Promise<LegalDoc> {
	try {
		const r = await backendJson<{ title: string; body: string; created_at: string }>(`/public/legal/${kind}?locale=${locale}`);
		if (r?.body) return buildDoc(r.body, r.title, r.created_at);
	} catch {
		/* aucune version publiée : texte d'origine */
	}
	return loadDoc(locale, kind);
}
