import { redirect } from '@sveltejs/kit';
import { requireStaff } from '$lib/server/guards';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = (event) => {
	const user = requireStaff(event);
	// L'ancien back-office /admin est remplacé par l'espace unifié /app/admin (seule la page de sécurité du compte reste ici).
	if (!event.url.pathname.startsWith('/admin/account')) redirect(303, '/app/admin');
	// MFA obligatoire pour le personnel (le backend l'impose aussi) : inscription forcée tant qu'elle n'est pas active.
	if (user.mfa_enabled === false && !event.url.pathname.startsWith('/admin/account')) redirect(303, '/admin/account?setup=mfa');
	return { user };
};
