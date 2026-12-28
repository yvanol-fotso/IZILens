import type { RequestHandler } from '@sveltejs/kit';
import { proxyToBackend } from '$lib/server/proxy';

const handler: RequestHandler = (event) => proxyToBackend(event, { target: '', deny: [/^auth(\/|$)/] });

export const GET = handler;
export const POST = handler;
export const PUT = handler;
export const PATCH = handler;
export const DELETE = handler;
