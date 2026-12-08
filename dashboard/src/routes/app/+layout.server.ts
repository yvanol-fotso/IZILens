import { redirect } from '@sveltejs/kit';
import { lockedPath } from '$lib/config/navigation';
import { requireUser } from '$lib/server/guards';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async (event) => {
	const user = requireUser(event);
	const path = event.url.pathname;
	const admin = user.role === 'super_admin';
	if (admin && !(path === '/app/admin' || path.startsWith('/app/admin/') || path === '/app/settings')) redirect(303, '/app/admin');
	if (lockedPath(path)) redirect(303, admin ? '/app/admin' : '/app');
	const pending = 0;
	return { user, pending };
};
