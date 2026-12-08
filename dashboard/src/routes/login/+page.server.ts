import { fail, redirect } from '@sveltejs/kit';
import { BackendError, backendJson } from '$lib/server/backend';
import { loginWithPassword } from '$lib/server/auth/service';
import { postLoginPath } from '$lib/server/auth/policy';
import { roleFromToken, setSession } from '$lib/server/auth/session';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ url }) => {
	const err = url.searchParams.get('error');
	const info = url.searchParams.get('info');
	return {
		next: url.searchParams.get('next') ?? '',
		email: url.searchParams.get('email') ?? '',
		notice: info === 'logged_out' ? 'auth.login.loggedOut' : info === 'registered' ? 'auth.login.registered' : info === 'check_email' ? 'auth.login.checkEmail' : info === 'verified' ? 'auth.login.verified' : info === 'bad_link' ? 'auth.login.badLink' : err === 'session' ? 'auth.login.sessionExpired' : null,
		oauthError: err && err !== 'session' ? `auth.errors.${err}` : null
	};
};

export const actions: Actions = {
	resend: async ({ request }) => {
		const email = String((await request.formData()).get('email') ?? '').trim().toLowerCase();
		if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return fail(400, { ok: false, errors: { email: 'auth.errors.email' }, values: { email } });
		try {
			await backendJson('/auth/resend-verification', { method: 'POST', json: { email } });
		} catch {
			/* réponse volontairement identique : aucune fuite d'existence de compte */
		}
		return { ok: true, message: 'auth.login.resent', values: { email } };
	},
	default: async ({ request, cookies }) => {
		const data = await request.formData();
		const email = String(data.get('email') ?? '').trim().toLowerCase();
		const password = String(data.get('password') ?? '');
		const mfaCode = String(data.get('mfa_code') ?? '').trim();
		const next = String(data.get('next') ?? '');

		const errors: Record<string, string> = {};
		if (!email) errors.email = 'auth.errors.required';
		else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errors.email = 'auth.errors.email';
		if (!password) errors.password = 'auth.errors.required';
		if (Object.keys(errors).length) return fail(400, { ok: false, errors, values: { email } });

		let role: string | null = null;
		try {
			const tokens = await loginWithPassword(email, password, mfaCode || undefined);
			setSession(cookies, tokens);
			role = roleFromToken(tokens.access_token);
		} catch (e) {
			const backendCode = e instanceof BackendError ? ((e.data as { error?: { code?: string } } | undefined)?.error?.code ?? '') : '';
			if (backendCode === 'MFA_REQUIRED' || backendCode === 'INVALID_MFA_CODE') {
				return fail(401, { ok: false, mfaRequired: true, message: backendCode === 'MFA_REQUIRED' ? 'auth.errors.mfaRequired' : 'auth.errors.mfaInvalid', values: { email } });
			}
			if (backendCode === 'EMAIL_NOT_VERIFIED') return fail(403, { ok: false, emailNotVerified: true, message: 'auth.login.emailNotVerified', values: { email } });
			const status = e instanceof BackendError ? e.status : 500;
			const message = status === 423 || status === 429 ? 'auth.errors.locked' : status === 503 ? 'auth.errors.unreachable' : status === 401 || status === 400 || status === 422 ? 'auth.errors.invalid' : 'auth.errors.generic';
			return fail(status === 503 ? 503 : 400, { ok: false, message, values: { email } });
		}
		// Équipe Kafintech (super admin) → espace d'administration ; organisation → espace applicatif.
		redirect(303, postLoginPath(role ? ({ role } as any) : null, role === 'super_admin' ? null : next || null));
	}
};
