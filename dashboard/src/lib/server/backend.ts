import { env } from '$env/dynamic/private';

export class BackendError extends Error {
	constructor(
		public status: number,
		public detail: string,
		public data?: unknown
	) {
		super(detail);
	}
}

export const backendBase = () => (env.BACKEND_SERVICE_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '');
export const apiPrefix = () => env.BACKEND_API_PREFIX ?? '/api/v1';
export const backendUrl = (path: string) => `${backendBase()}${apiPrefix()}${path.startsWith('/') ? path : `/${path}`}`;

export async function publicBackend(path: string, init: RequestInit = {}): Promise<Response> {
	return fetch(backendUrl(path), { ...init, signal: init.signal ?? AbortSignal.timeout(60_000) });
}

export function extractDetail(data: unknown, fallback: string): string {
	if (!data || typeof data !== 'object') return typeof data === 'string' && data ? data : fallback;
	const d = data as Record<string, any>;
	const v = d.detail ?? d.message ?? d.error;
	if (typeof v === 'string') return v;
	if (Array.isArray(v)) return v.map((x) => x?.msg ?? JSON.stringify(x)).join(', ');
	if (v && typeof v === 'object') return v.message ?? JSON.stringify(v);
	return fallback;
}

export async function backendError(res: Response): Promise<{ status: number; code?: string; message: string }> {
	let message = `HTTP ${res.status}`;
	let code: string | undefined;
	try {
		const body = await res.json();
		const detail = body?.detail ?? body?.message;
		if (typeof detail === 'string') message = detail;
		else if (Array.isArray(detail) && detail[0]?.msg) message = detail[0].msg;
		code = body?.code ?? body?.error?.code;
		if (typeof body?.error?.message === 'string') message = body.error.message;
	} catch {
	}
	return { status: res.status, code, message };
}


export interface RequestOptions {
	method?: string;
	token?: string | null;
	query?: Record<string, string | number | boolean | undefined | null>;
	json?: unknown;
	form?: FormData | URLSearchParams;
	headers?: Record<string, string>;
}

export async function backendRequest(path: string, opts: RequestOptions = {}): Promise<Response> {
	const url = new URL(backendUrl(path));
	for (const [k, v] of Object.entries(opts.query ?? {})) {
		if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, String(v));
	}
	const headers = new Headers(opts.headers);
	if (opts.token) headers.set('authorization', `Bearer ${opts.token}`);
	headers.set('accept', headers.get('accept') ?? 'application/json');

	let body: BodyInit | undefined;
	if (opts.json !== undefined) {
		headers.set('content-type', 'application/json');
		body = JSON.stringify(opts.json);
	} else if (opts.form) {
		body = opts.form;
	}

	const method = opts.method ?? (body ? 'POST' : 'GET');
	for (let attempt = 1; ; attempt++) {
		try {
			return await fetch(url, { method, headers, body });
		} catch (e) {
			console.error(`backend ${method} ${url.pathname} failed (attempt ${attempt})`, (e as Error).cause ?? e);
			if (method !== 'GET' || attempt >= 8) throw new BackendError(503, 'backend_unreachable');
			await new Promise((done) => setTimeout(done, attempt * 1000));
		}
	}
}

export async function backendJson<T = unknown>(path: string, opts: RequestOptions = {}): Promise<T> {
	const res = await backendRequest(path, opts);
	const text = await res.text();
	let data: unknown = null;
	if (text) {
		try {
			data = JSON.parse(text);
		} catch {
			data = text;
		}
	}
	if (!res.ok) throw new BackendError(res.status, extractDetail(data, res.statusText), data);
	return data as T;
}
