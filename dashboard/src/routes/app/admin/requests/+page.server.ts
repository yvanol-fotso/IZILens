import { fail } from '@sveltejs/kit';
import { actionError, createApi } from '$lib/server/api';
import { EP } from '$lib/server/endpoints';
import { requireSuperAdmin } from '$lib/server/guards';
import type { Actions, PageServerLoad, RequestEvent } from './$types';

const STATUSES = ['new', 'in_review', 'contacted', 'qualified', 'closed'];

export const load: PageServerLoad = async (event) => {
	requireSuperAdmin(event);
	const sp = event.url.searchParams;
	const status = STATUSES.find((s) => s === sp.get('status')) ?? '';
	const page = Math.max(1, Number(sp.get('page')) || 1);
	const api = createApi(event);
	const list = await api.get<{ items: Record<string, any>[]; total: number }>(EP.admin.publicRequests, { status, page, page_size: 20 });
	const id = sp.get('id');
	const current = id ? await api.safe(api.get<Record<string, any>>(EP.admin.publicRequest(id)), null) : null;
	return { status, page, requests: list.items, total: list.total, current };
};

async function post(event: RequestEvent, path: (id: string) => string, payload: (d: FormData) => object) {
	requireSuperAdmin(event);
	const d = await event.request.formData();
	try {
		await createApi(event).post(path(String(d.get('id') ?? '')), payload(d));
	} catch (e) {
		return fail(400, { ok: false, message: actionError(e).message });
	}
	return { ok: true };
}

export const actions: Actions = {
	status: (event) => post(event, EP.admin.publicRequestStatus, (d) => ({ status: String(d.get('status')) })),
	note: (event) => post(event, EP.admin.publicRequestNotes, (d) => ({ note: String(d.get('note') ?? '').trim() }))
};
