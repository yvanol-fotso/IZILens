import { fail, redirect } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

const TEXT = ['company_name', 'registration_number', 'country_code', 'legal_form', 'tax_id', 'incorporation_date', 'address', 'website', 'contact_email', 'reference'];
const FILES = ['registration_certificate', 'articles_of_association', 'proof_of_address', 'tax_certificate', 'director_id', 'ubo_declaration'];

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:create');
	return {};
};

export const actions: Actions = {
	default: async (event) => {
		requirePermission(event, 'cases:create');
		const d = await event.request.formData();
		const values: Record<string, string> = {};
		for (const k of TEXT) values[k] = String(d.get(k) ?? '').trim();
		values.country_code = values.country_code.toUpperCase();
		if (!values.company_name || !values.registration_number || values.country_code.length !== 2)
			return fail(400, { values, error: 'Raison sociale, numéro d’immatriculation et pays sont obligatoires.' });
		const cert = d.get('registration_certificate');
		if (!(cert instanceof File) || !cert.size) return fail(400, { values, error: 'L’extrait d’immatriculation est obligatoire.' });

		const body = new FormData();
		for (const k of TEXT) if (values[k]) body.append(k, values[k]);
		for (const k of ['directors', 'ubos']) {
			const raw = String(d.get(k) ?? '[]');
			try {
				const people = (JSON.parse(raw) as Record<string, any>[]).filter((p) => String(p.full_name ?? '').trim());
				if (people.length) body.append(k, JSON.stringify(people));
			} catch {
				/* ignoré : liste vide */
			}
		}
		for (const k of FILES) {
			const f = d.get(k);
			if (f instanceof File && f.size) body.append(k, f, f.name || k);
		}
		for (const f of d.getAll('other')) if (f instanceof File && f.size) body.append('other', f, f.name || 'document');

		let id: string;
		try {
			const created = await createApi(event).postForm<{ id: string }>(EP.kyb.cases, body);
			id = created.id;
		} catch (e) {
			return fail(400, { values, error: actionError(e).message });
		}
		redirect(303, `/app/kyb/${id}`);
	}
};
