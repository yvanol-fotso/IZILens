import { error } from '@sveltejs/kit';
import { SDK_JS, SDK_PY } from '$lib/server/sdk';
import type { RequestHandler } from './$types';

export const GET: RequestHandler = ({ params, locals }) => {
	if (!locals.user) error(401);
	const py = params.lang === 'python';
	if (!py && params.lang !== 'js') error(404);
	return new Response(py ? SDK_PY : SDK_JS, {
		headers: {
			'content-type': 'text/plain; charset=utf-8',
			'content-disposition': `attachment; filename="${py ? 'izilens.py' : 'izilens.mjs'}"`
		}
	});
};
