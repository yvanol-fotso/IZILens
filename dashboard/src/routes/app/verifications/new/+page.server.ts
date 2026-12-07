import { fail, redirect } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requirePermission } from '$lib/server/guards';
import type { Actions, PageServerLoad } from './$types';

const MAX = 8 * 1024 * 1024;

interface Coverage {
	country_code: string;
	document_type: string;
	label_fr: string;
	label_en: string;
	sides_required: string[];
}

/** Repli si la matrice de couverture n'est pas joignable : la CNI camerounaise est le seul document lu aujourd'hui. */
const FALLBACK: Coverage[] = [
	{ country_code: 'CM', document_type: 'cni_cm', label_fr: "Carte nationale d'identité (Cameroun)", label_en: 'National identity card (Cameroon)', sides_required: ['front'] }
];

export const load: PageServerLoad = async (event) => {
	requirePermission(event, 'cases:create');
	let coverage: Coverage[] = [];
	try {
		const res = await createApi(event).get<{ supported?: Coverage[] }>('/kyc/coverage');
		coverage = res?.supported ?? [];
	} catch {
		coverage = [];
	}
	const locale = event.locals.locale === 'en' ? 'en' : 'fr';
	const list = coverage.length ? coverage : FALLBACK;
	return {
		documents: list.map((c) => ({
			value: `${c.country_code}:${c.document_type}`,
			label: `${c.country_code} · ${locale === 'en' ? c.label_en : c.label_fr}`,
			sides: c.sides_required
		}))
	};
};

export const actions: Actions = {
	default: async (event) => {
		requirePermission(event, 'cases:create');
		const d = await event.request.formData();
		const front = d.get('front');
		const back = d.get('back');
		const reference = String(d.get('reference') ?? '').trim();
		const [country, documentType] = String(d.get('document') ?? 'CM:cni_cm').split(':');
		const liveness = String(d.get('liveness') ?? 'none');
		const withLiveness = liveness === 'link' || liveness === 'video';

		if (!(front instanceof File) || front.size === 0) return fail(400, { ok: false, message: 'Le recto du document est obligatoire.' });
		if (front.size > MAX || (back instanceof File && back.size > MAX)) return fail(413, { ok: false, message: 'Image trop lourde (8 Mo maximum).' });

		const out = new FormData();
		out.set('country_code', (country || 'CM').toUpperCase());
		out.set('document_type', documentType || 'cni_cm');
		out.set('language', event.locals.locale === 'en' ? 'en' : 'fr');
		if (reference) out.set('reference', reference);
		if (withLiveness) out.set('journey_code', 'kyc_liveness');
		out.set('front', front, front.name);
		if (back instanceof File && back.size > 0) out.set('back', back, back.name);

		let id: string | undefined;
		try {
			const created = await createApi(event).postForm<{ id?: string }>(EP.kyc.cases, out);
			id = created?.id;
		} catch (e) {
			const err = actionError(e);
			return fail(err.status >= 400 && err.status < 600 ? err.status : 500, { ok: false, message: err.message });
		}
		redirect(303, id ? `/app/verifications/${id}${withLiveness ? `?liveness=${liveness}` : ''}` : '/app/verifications');
	}
};
