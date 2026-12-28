import { json } from '@sveltejs/kit';
import { backendError, publicBackend } from '$lib/server/backend';
import type { RequestHandler } from './$types';

const MAX_FRAME = 6 * 1024 * 1024;
const PREFIX = /^data:image\/(jpeg|png|webp);base64,/;

export const POST: RequestHandler = async ({ params, request }) => {
	let frames: unknown;
	try {
		frames = (await request.json())?.frames;
	} catch {
		return json({ message: 'Invalid request' }, { status: 400 });
	}
	if (!Array.isArray(frames) || !frames.length || frames.length > 6 || frames.some((f) => typeof f !== 'string' || !PREFIX.test(f))) {
		return json({ message: 'Invalid captures' }, { status: 400 });
	}
	const out = new FormData();
	for (const [i, frame] of (frames as string[]).entries()) {
		const bytes = Buffer.from(frame.replace(PREFIX, ''), 'base64');
		if (!bytes.length || bytes.length > MAX_FRAME) return json({ message: 'Invalid captures' }, { status: 400 });
		out.append('frames', new Blob([bytes], { type: 'image/jpeg' }), `frame-${i}.jpg`);
	}
	try {
		const res = await publicBackend('/liveness/session/frames', {
			method: 'POST',
			headers: { 'X-Liveness-Token': params.token },
			body: out
		});
		if (!res.ok) {
			const err = await backendError(res);
			return json({ message: err.message, code: err.code }, { status: err.status });
		}
		return json(await res.json());
	} catch {
		return json({ message: 'Service temporarily unavailable' }, { status: 503 });
	}
};
