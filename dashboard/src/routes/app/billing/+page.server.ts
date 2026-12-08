import { fail, redirect } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { loadPricing } from '$lib/server/content';
import { EPX } from '$lib/server/endpoints';
import type { Actions, PageServerLoad } from './$types';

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
	const pricing = (await loadPricing()).data;
	return { subscription, consumption, invoices, error, credits, pricing };
};

export const actions: Actions = {
	/** « Choisir ce forfait » : valide l'abonnement (crédits + facture + clé Live), puis renvoie vers les clés API. */
	subscribe: async (event) => {
		const d = await event.request.formData();
		const plan_code = String(d.get('plan_code') ?? '');
		const currency = String(d.get('currency') ?? 'XOF');
		const cycle = String(d.get('cycle') ?? 'monthly') === 'annual' ? 'annual' : 'monthly';
		try {
			await createApi(event).post(EPX.credits.subscribe, { plan_code, currency, cycle });
		} catch (e) {
			return fail(400, { error: actionError(e).message, code: (e as any)?.code ?? null });
		}
		redirect(303, '/app/api-keys?subscribed=1');
	}
};
