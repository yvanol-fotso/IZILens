import { redirect } from '@sveltejs/kit';

/** Anciennes adresses du back-office (/admin/…) : tout est désormais sous /app/admin. */
export const load = () => redirect(303, '/app/admin');
