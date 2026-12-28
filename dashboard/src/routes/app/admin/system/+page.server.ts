import { authConfig } from '$lib/server/auth/config';
import { backendRequest } from '$lib/server/backend';
import { publicApiUrl } from '$lib/server/public-url';
import { EP } from '$lib/server/endpoints';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ url }) => {
	const res = await backendRequest(EP.health).catch(() => null);
	return { healthy: !!res?.ok, baseUrl: publicApiUrl(url), oidc: authConfig.googleConfigured, loginFormat: authConfig.loginFormat };
};
