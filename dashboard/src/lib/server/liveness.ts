import type { RequestEvent } from '@sveltejs/kit';
import type { LivenessStats, SessionRow } from '$lib/components/liveness';
import { actionError, createApi } from './api';
import { EP } from './endpoints';

const PAGE_SIZE = 20;

/** Charge la liste des sessions (liveness ou biométrie) et les compteurs pour les pages du menu « Modules ». */
export async function loadSessions(event: RequestEvent, mode: 'liveness' | 'biometrics') {
	const sp = event.url.searchParams;
	const pageNo = Math.max(1, Number(sp.get('page') || 1));
	const api = createApi(event);
	const query = { status: sp.get('status') || undefined, search: sp.get('search') || undefined };
	const endpoint = mode === 'biometrics' ? EP.biometrics.sessions : EP.liveness.sessions;
	try {
		const [list, stats] = await Promise.all([
			api.paged<SessionRow>(endpoint, query, pageNo, PAGE_SIZE),
			api.safe(api.get<LivenessStats>(EP.liveness.stats), null as LivenessStats | null)
		]);
		return { mode, items: list.items, total: list.total, pageNo, pageSize: PAGE_SIZE, stats, error: null as string | null };
	} catch (e) {
		return { mode, items: [] as SessionRow[], total: 0, pageNo, pageSize: PAGE_SIZE, stats: null as LivenessStats | null, error: actionError(e).message };
	}
}
