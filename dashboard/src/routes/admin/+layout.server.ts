import { redirect } from '@sveltejs/kit';
import { requireStaff } from '$lib/server/guards';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = (event) => {
	const user = requireStaff(event);
	if (!event.url.pathname.startsWith('/admin/account')) redirect(303, '/app/admin');
	if (user.mfa_enabled === false && !event.url.pathname.startsWith('/admin/account')) redirect(303, '/admin/account?setup=mfa');
	return { user };
};
