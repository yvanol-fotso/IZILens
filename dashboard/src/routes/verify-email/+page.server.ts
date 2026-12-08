import { redirect } from '@sveltejs/kit';
import { backendJson } from '$lib/server/backend';
import type { PageServerLoad } from './$types';

/** Lien reçu par e-mail : confirme l'adresse puis renvoie vers la page de connexion. */
export const load: PageServerLoad = async ({ url }) => {
	const token = url.searchParams.get('token') ?? '';
	let ok = false;
	try {
		await backendJson('/auth/verify-email', { method: 'POST', json: { token } });
		ok = true;
	} catch {
		ok = false;
	}
	redirect(303, ok ? '/login?info=verified' : '/login?info=bad_link');
};
