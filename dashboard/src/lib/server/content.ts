import { backendJson } from '$lib/server/backend';
import { DEFAULT_PRICING_GRID, withDefaults } from '$lib/config/pricing';
import type { Locale } from '$lib/i18n/locales';
import { buildDoc, loadDoc, type LegalDoc } from '$lib/server/markdown';

export async function loadPricing(): Promise<{ version: number; data: typeof DEFAULT_PRICING_GRID }> {
	try {
		const r = await backendJson<{ version: number; data: typeof DEFAULT_PRICING_GRID }>('/public/pricing');
		if (r?.data) return { ...r, data: withDefaults(r.data, DEFAULT_PRICING_GRID) };
	} catch {
	}
	return { version: 0, data: DEFAULT_PRICING_GRID };
}

export async function loadLegal(locale: Locale, kind: 'terms' | 'privacy' | 'cookies'): Promise<LegalDoc> {
	try {
		const r = await backendJson<{ title: string; body: string; created_at: string }>(`/public/legal/${kind}?locale=${locale}`);
		if (r?.body) return buildDoc(r.body, r.title, r.created_at);
	} catch {
	}
	return loadDoc(locale, kind);
}
