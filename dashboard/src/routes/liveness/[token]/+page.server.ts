import { backendError, publicBackend } from '$lib/server/backend';
import type { PageServerLoad } from './$types';

export interface LivenessView {
	status: string;
	language: 'fr' | 'en';
	reference: string | null;
	challenge: string[];
	expires_at: string;
	submissions_left: number;
	can_submit: boolean;
	message: string | null;
}

/** Page publique : la personne vérifiée n'a pas de compte, le jeton du lien suffit (limité à un dossier). */
export const load: PageServerLoad = async ({ params, setHeaders }) => {
	setHeaders({ 'cache-control': 'no-store', 'referrer-policy': 'no-referrer' });
	try {
		const res = await publicBackend('/liveness/session', { headers: { 'X-Liveness-Token': params.token } });
		if (!res.ok) {
			const err = await backendError(res);
			return { token: params.token, view: null as LivenessView | null, error: err.status === 401 ? 'invalid' : 'unavailable' };
		}
		return { token: params.token, view: (await res.json()) as LivenessView, error: null as string | null };
	} catch {
		return { token: params.token, view: null as LivenessView | null, error: 'unavailable' };
	}
};
