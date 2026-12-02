import { actionError, createApi } from '$lib/server/api';
import { EPX } from '$lib/server/endpoints';
import type { PageServerLoad } from './$types';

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
	return { subscription, consumption, invoices, error };
};
