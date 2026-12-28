import { env } from '$env/dynamic/public';
import { apiPrefix, backendBase } from './backend';

const LOCAL = ['localhost', '127.0.0.1', '[::1]'];

export function publicApiUrl(url: URL): string {
	const configured = env.PUBLIC_API_URL?.trim().replace(/\/+$/, '');
	if (configured) return configured;
	return LOCAL.includes(url.hostname) ? `${backendBase()}${apiPrefix()}` : `${url.origin}${apiPrefix()}`;
}
