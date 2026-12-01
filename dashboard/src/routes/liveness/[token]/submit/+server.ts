import { json } from '@sveltejs/kit';
import { backendError, publicBackend } from '$lib/server/backend';
import type { RequestHandler } from './$types';

const MAX_FRAME = 6 * 1024 * 1024;
const PREFIX = /^data:image\/(jpeg|png|webp);base64,/;

/**
 * Relais des captures vers le backend : le navigateur ne parle jamais directement à l'API.
 * Le navigateur envoie du JSON `{ frames: ["data:image/jpeg;base64,…", …] }` dans l'ordre du défi ;
 * on les retransmet en multipart (`frames` répété) à `POST /liveness/session/frames`.
 */
export const POST: RequestHandler = async ({ params, request }) => {
	let frames: unknown;
	try {
		frames = (await request.json())?.frames;
	} catch {
		return json({ message: 'Requête invalide' }, { status: 400 });
	}
	if (!Array.isArray(frames) || !frames.length || frames.length > 6 || frames.some((f) => typeof f !== 'string' || !PREFIX.test(f))) {
		return json({ message: 'Captures invalides' }, { status: 400 });
	}
	const out = new FormData();
	for (const [i, frame] of (frames as string[]).entries()) {
		const bytes = Buffer.from(frame.replace(PREFIX, ''), 'base64');
		if (!bytes.length || bytes.length > MAX_FRAME) return json({ message: 'Captures invalides' }, { status: 400 });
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
		return json({ message: 'Service momentanément indisponible' }, { status: 503 });
	}
};
