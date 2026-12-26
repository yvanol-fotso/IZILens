import { error } from '@sveltejs/kit';
import { marked } from 'marked';
import type { Locale } from '$lib/i18n/locales';

const files = import.meta.glob('/src/content/*/*.md', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;

export interface LegalDoc {
	title: string;
	updated: string;
	html: string;
	toc: { id: string; text: string }[];
}

const slugify = (s: string) =>
	s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');

function frontmatter(source: string): { meta: Record<string, string>; body: string } {
	const raw = source.replace(/\r\n/g, '\n'); // fichiers enregistrés sous Windows
	const m = raw.match(/^---\n([\s\S]*?)\n---\n?/);
	if (!m) return { meta: {}, body: raw };
	const meta: Record<string, string> = {};
	for (const line of m[1].split('\n')) {
		const i = line.indexOf(':');
		if (i > 0) meta[line.slice(0, i).trim()] = line.slice(i + 1).trim().replace(/^["']|["']$/g, '');
	}
	return { meta, body: raw.slice(m[0].length) };
}

export function loadDoc(locale: Locale, slug: string): LegalDoc {
	const raw = files[`/src/content/${locale}/${slug}.md`] ?? files[`/src/content/fr/${slug}.md`];
	if (!raw) error(404, { message: 'not_found', code: 'not_found' });
	const { meta, body } = frontmatter(raw);
	return buildDoc(body, meta.title ?? slug, meta.updated ?? '');
}

export function staticMarkdown(locale: Locale, slug: string): { title: string; body: string } {
	const raw = files[`/src/content/${locale}/${slug}.md`] ?? files[`/src/content/fr/${slug}.md`] ?? '';
	const { meta, body } = frontmatter(raw);
	return { title: meta.title ?? slug, body: body.trim() };
}

export function buildDoc(body: string, title: string, updated: string): LegalDoc {
	const toc: LegalDoc['toc'] = [];
	let html = marked.parse(body, { async: false }) as string;
	html = html.replace(/<\/?(script|iframe|object|embed|style)[^>]*>/gi, '').replace(/\son\w+\s*=\s*("[^"]*"|'[^']*')/gi, '');
	html = html.replace(/<h([23])>(.*?)<\/h\1>/g, (_m, level: string, inner: string) => {
		const text = inner.replace(/<[^>]+>/g, '');
		const id = slugify(text);
		if (level === '2') toc.push({ id, text });
		return `<h${level} id="${id}">${inner}</h${level}>`;
	});
	return { title, updated, html, toc };
}
