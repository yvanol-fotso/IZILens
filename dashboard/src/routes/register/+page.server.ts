import { fail, redirect } from '@sveltejs/kit';
import { BackendError, backendJson } from '$lib/server/backend';
import { EP } from '$lib/server/endpoints';
import { postLoginPath } from '$lib/server/auth/policy';
import { roleFromToken, setSession } from '$lib/server/auth/session';
import type { TokenPair } from '$lib/types/auth';
import type { Actions } from './$types';

/**
 * Inscription : le backend crée le compte ET l'organisation (active, modules par défaut) et renvoie les jetons.
 * La personne est connectée immédiatement : pas d'attente de validation par Kafintech.
 */
export const actions: Actions = {
	default: async ({ request, cookies }) => {
		const d = await request.formData();
		const full_name = String(d.get('full_name') ?? '').trim();
		const organization_name = String(d.get('organization_name') ?? '').trim();
		const email = String(d.get('email') ?? '').trim().toLowerCase();
		const password = String(d.get('password') ?? '');
		const confirm = String(d.get('confirm') ?? '');
		const values = { full_name, email, organization_name };

		const errors: Record<string, string> = {};
		if (!full_name) errors.full_name = 'auth.errors.required';
		if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errors.email = 'auth.errors.email';
		if (password.length < 12) errors.password = 'auth.errors.passwordShort';
		if (confirm !== password) errors.confirm = 'auth.errors.passwordMismatch';
		if (Object.keys(errors).length) return fail(400, { ok: false, errors, values });

		let role: string | null = null;
		try {
			const tokens = await backendJson<TokenPair>(EP.auth.register, {
				method: 'POST',
				json: { full_name, email, password, ...(organization_name ? { organization_name } : {}) }
			});
			setSession(cookies, tokens);
			role = roleFromToken(tokens.access_token);
		} catch (e) {
			const status = e instanceof BackendError ? e.status : 500;
			const message = status === 503 ? 'auth.errors.unreachable' : e instanceof BackendError ? e.detail : 'auth.errors.generic';
			return fail(status === 503 ? 503 : 400, { ok: false, message, values });
		}
		redirect(303, postLoginPath(role ? ({ role } as any) : null));
	}
};
