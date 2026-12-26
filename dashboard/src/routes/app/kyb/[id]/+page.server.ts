import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

const FILES = ['registration_certificate', 'articles_of_association', 'proof_of_address', 'tax_certificate', 'director_id', 'ubo_declaration'];

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:read');
	const item = await createApi(event).get<Record<string, any>>(EP.kyb.one(event.params.id));
	return { item };
};

export const actions: Actions = {
	documents: async (event) => {
		requirePermission(event, 'cases:read');
		const d = await event.request.formData();
		const body = new FormData();
		let count = 0;
		for (const k of FILES) {
			const f = d.get(k);
			if (f instanceof File && f.size) { body.append(k, f, f.name || k); count++; }
		}
		for (const f of d.getAll('other')) if (f instanceof File && f.size) { body.append('other', f, f.name || 'document'); count++; }
		if (!count) return fail(400, { error: 'Add at least one document.' });
		try {
			await createApi(event).postForm(EP.kyb.documents(event.params.id), body);
			return { ok: 'documents' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	},
	reanalyze: async (event) => {
		requirePermission(event, 'cases:read');
		try {
			await createApi(event).post(EP.kyb.reanalyze(event.params.id));
			return { ok: 'reanalyzed' };
		} catch (e) {
			return fail(400, { error: actionError(e).message });
		}
	}
};
