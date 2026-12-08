import { requireSuperAdmin } from '$lib/server/guards';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = (event) => {
	requireSuperAdmin(event);
	return {};
};
