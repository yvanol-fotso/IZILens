import { redirect } from '@sveltejs/kit';
import { lockedPath } from '$lib/config/navigation';
import { requireUser } from '$lib/server/guards';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async (event) => {
	const user = requireUser(event);
	const path = event.url.pathname;
	const admin = user.role === 'super_admin';
	// Équipe Kafintech : uniquement l'espace d'administration (et ses propres paramètres).
	if (admin && !(path === '/app/admin' || path.startsWith('/app/admin/') || path === '/app/settings')) redirect(303, '/app/admin');
	// Fonctionnalité verrouillée (lib/config/features.ts) : accès direct refusé.
	if (lockedPath(path)) redirect(303, admin ? '/app/admin' : '/app');
	const pending = 0;
	return { user, pending };
};
