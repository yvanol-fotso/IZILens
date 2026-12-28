import { env } from '$env/dynamic/public';
import { apiPrefix, backendBase } from './backend';

const LOCAL = ['localhost', '127.0.0.1', '[::1]'];

/**
 * Adresse de l'API à communiquer aux intégrateurs (page Développeurs, Admin → Système).
 * Jamais l'adresse interne du backend hors développement : PUBLIC_API_URL, sinon le domaine du site.
 */
export function publicApiUrl(url: URL): string {
	const configured = env.PUBLIC_API_URL?.trim().replace(/\/+$/, '');
	if (configured) return configured;
	return LOCAL.includes(url.hostname) ? `${backendBase()}${apiPrefix()}` : `${url.origin}${apiPrefix()}`;
}
