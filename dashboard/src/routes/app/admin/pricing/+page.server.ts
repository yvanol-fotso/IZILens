import { fail } from '@sveltejs/kit';
import { PRICING_CURRENCIES } from '$lib/config/admin-config';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const api = createApi(event);
	const [pricing, history] = await Promise.all([
		api.get<{ version: number; data: any }>(EP.admin.contentPricing),
		api.safe(api.list<any>(EP.admin.contentPricingHistory), [])
	]);
	return { pricing: { ...pricing.data, version: pricing.version }, history, currencies: PRICING_CURRENCIES };
};

/** `plans.starter.monthly.CAD` → objet imbriqué. */
function nest(entries: [string, string][]) {
	const out: Record<string, any> = {};
	for (const [k, v] of entries) {
		if (!k.startsWith('p:')) continue;
		const parts = k.slice(2).split('.');
		let cur = out;
		for (let i = 0; i < parts.length - 1; i++) cur = cur[parts[i]] ??= {};
		if (v !== '') cur[parts.at(-1)!] = Number(v);
	}
	return out;
}

export const actions: Actions = {
	save: async (event) => {
		requireSuperAdmin(event);
		const fd = await event.request.formData();
		const data = nest([...fd.entries()].map(([k, v]) => [k, String(v)]));
		data.integration_fee = { ...(data.integration_fee ?? {}), enabled: fd.get('integration_enabled') === 'on' };
		const reason = String(fd.get('reason') ?? '').trim();
		if (!reason) return fail(400, { ok: false, errors: { reason: 'contact.errors.required' } });
		try {
			// Nouvelle version : la précédente est conservée (historique) ; site public et facturation lisent la même grille.
			await createApi(event).put(EP.admin.contentPricing, { data, reason });
		} catch (e) {
			return fail(400, { ok: false, message: actionError(e).message });
		}
		return { ok: true };
	}
};
