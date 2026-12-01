<script lang="ts">
	import type { Snippet } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { ChevronLeft, ChevronRight, CircleCheck, CircleAlert, FilePlus2, ScanFace, Search } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';

	export interface SessionRow {
		id: string;
		case_id: string;
		case_reference: string | null;
		case_status: string;
		status: string;
		created_at: string;
		expires_at: string;
		completed_at: string | null;
		submissions: number;
		max_submissions: number;
		sent_by_email: boolean;
		created_by: string;
		liveness_result: string | null;
		match_result: string | null;
		match_score: number | null;
		threshold: number | null;
		final_result: string;
		failure_reason: string | null;
		source?: string;
	}
	export interface Stats {
		total: number;
		pending: number;
		passed: number;
		review: number;
		failed: number;
		expired: number;
		threshold: number;
		review_margin: number;
		engine: string;
		models_ready: boolean;
	}

	let {
		mode,
		items,
		total,
		pageNo,
		pageSize,
		stats,
		error,
		children
	}: {
		mode: 'liveness' | 'biometrics';
		items: SessionRow[];
		total: number;
		pageNo: number;
		pageSize: number;
		stats: Stats | null;
		error?: string | null;
		children?: Snippet;
	} = $props();

	const i18n = getI18n();
	const T = {
		fr: {
			liveness: { title: 'Liveness & détection faciale', subtitle: 'Présence réelle de la personne et comparaison de son visage avec la photo du document.' },
			biometrics: { title: 'Biométrie faciale', subtitle: 'Comparaison du visage capturé avec la photo extraite du document.' },
			how: 'Deux méthodes : un lien / QR code que la personne ouvre (de face, puis tête à gauche et à droite), ou une vidéo déposée par votre équipe. Dans les deux cas, le visage est comparé à la photo extraite du document.',
			newCase: 'Nouvelle vérification',
			stats: { total: 'Sessions', pending: 'En attente', passed: 'Validées', review: 'En revue', failed: 'Échouées', expired: 'Expirées' },
			engine: 'Moteur',
			ready: 'Modèles de visage chargés',
			notReady: 'Modèles de visage absents : vérifiez FACE_MODELS_DIR',
			threshold: 'Seuil de similarité',
			grey: 'zone grise',
			all: 'Tous les statuts',
			search: 'Référence du dossier',
			cols: { source: 'Méthode', case: 'Dossier', created: 'Créée', status: 'Statut', liveness: 'Liveness', match: 'Comparaison', score: 'Similarité', tries: 'Essais', reason: 'Motif' },
			empty: 'Aucune session pour le moment.',
			open: 'Ouvrir',
			noRef: 'sans réf.',
			st: { pending: 'En attente', passed: 'Validé', failed: 'Échec', review: 'En revue', expired: 'Expiré', cancelled: 'Remplacé', inconclusive: 'Non concluant' } as Record<string, string>,
			reasons: {
				NO_FACE: 'Aucun visage',
				MULTIPLE_FACES: 'Plusieurs visages',
				FACE_TOO_SMALL: 'Visage trop loin',
				NOT_FRONTAL: 'Pas de face',
				TURN_NOT_DETECTED: 'Rotation non détectée',
				DIFFERENT_PERSON: 'Personnes différentes',
				INVALID_FRAME: 'Image illisible',
				NO_PORTRAIT: 'Pas de photo sur le document',
				FACE_MISMATCH: 'Visage différent du document',
				ENGINE_UNAVAILABLE: 'Moteur indisponible'
			} as Record<string, string>,
			pageOf: (a: number, b: number) => `Page ${a} / ${b}`
		},
		en: {
			liveness: { title: 'Liveness & face detection', subtitle: 'Real presence of the person and face match with the document photo.' },
			biometrics: { title: 'Face biometrics', subtitle: 'Comparison of the captured face with the photo extracted from the document.' },
			how: 'Two methods: a link / QR code the person opens (facing, then head left and right), or a video uploaded by your team. Either way, the face is compared with the photo extracted from the document.',
			newCase: 'New verification',
			stats: { total: 'Sessions', pending: 'Pending', passed: 'Passed', review: 'In review', failed: 'Failed', expired: 'Expired' },
			engine: 'Engine',
			ready: 'Face models loaded',
			notReady: 'Face models missing: check FACE_MODELS_DIR',
			threshold: 'Similarity threshold',
			grey: 'grey zone',
			all: 'All statuses',
			search: 'Case reference',
			cols: { source: 'Method', case: 'Case', created: 'Created', status: 'Status', liveness: 'Liveness', match: 'Face match', score: 'Similarity', tries: 'Tries', reason: 'Reason' },
			empty: 'No sessions yet.',
			open: 'Open',
			noRef: 'no ref.',
			st: { pending: 'Pending', passed: 'Passed', failed: 'Failed', review: 'In review', expired: 'Expired', cancelled: 'Replaced', inconclusive: 'Inconclusive' } as Record<string, string>,
			reasons: {
				NO_FACE: 'No face',
				MULTIPLE_FACES: 'Several faces',
				FACE_TOO_SMALL: 'Face too far',
				NOT_FRONTAL: 'Not frontal',
				TURN_NOT_DETECTED: 'Turn not detected',
				DIFFERENT_PERSON: 'Different people',
				INVALID_FRAME: 'Unreadable image',
				NO_PORTRAIT: 'No photo on document',
				FACE_MISMATCH: 'Face differs from document',
				ENGINE_UNAVAILABLE: 'Engine unavailable'
			} as Record<string, string>,
			pageOf: (a: number, b: number) => `Page ${a} / ${b}`
		}
	};
	const tx = $derived(T[i18n.locale === 'en' ? 'en' : 'fr']);
	const head = $derived(tx[mode]);
	const pages = $derived(Math.max(1, Math.ceil(total / pageSize)));
	const statuses = $derived(mode === 'biometrics' ? ['passed', 'review', 'failed'] : ['pending', 'passed', 'review', 'failed', 'expired', 'cancelled']);

	let search = $state(page.url.searchParams.get('search') ?? '');
	const status = $derived(page.url.searchParams.get('status') ?? '');

	function go(params: Record<string, string | number | null>) {
		const url = new URL(page.url);
		for (const [k, v] of Object.entries(params)) {
			if (v === null || v === '') url.searchParams.delete(k);
			else url.searchParams.set(k, String(v));
		}
		goto(url, { keepFocus: true, noScroll: true });
	}

	const date = (iso: string | null) =>
		iso
			? new Date(iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`).toLocaleString(i18n.locale === 'en' ? 'en-GB' : 'fr-FR', {
					day: '2-digit',
					month: 'short',
					hour: '2-digit',
					minute: '2-digit'
				})
			: '—';
	const tone = (s?: string | null) => (s === 'passed' ? 'ok' : s === 'failed' ? 'ko' : s === 'pending' ? 'info' : s ? 'warn' : '');
	const pct = (v: number | null) => (v == null ? '—' : `${Math.round(v * 100)} %`);
</script>

<header class="head">
	<div>
		<h1>{head.title}</h1>
		<p class="muted">{head.subtitle}</p>
	</div>
	<a class="btn primary" href="/app/verifications/new"><FilePlus2 size={16} />{tx.newCase}</a>
</header>

{#if stats}
	<div class="stats">
		{#each ['total', 'pending', 'passed', 'review', 'failed', 'expired'] as const as k (k)}
			<div class="stat {k}"><span>{tx.stats[k]}</span><b>{stats[k]}</b></div>
		{/each}
	</div>
	<div class="engine" class:bad={!stats.models_ready}>
		{#if stats.models_ready}<CircleCheck size={16} />{tx.ready}{:else}<CircleAlert size={16} />{tx.notReady}{/if}
		<span class="sep">·</span>{tx.engine} <code>{stats.engine}</code>
		<span class="sep">·</span>{tx.threshold} <b>{pct(stats.threshold)}</b>
		<small>({tx.grey} {pct(stats.threshold)}–{pct(stats.threshold + stats.review_margin)})</small>
	</div>
{/if}

{@render children?.()}

<p class="how"><ScanFace size={18} />{tx.how}</p>

{#if error}<p class="err" role="alert">{error}</p>{/if}

<section class="card">
	<form
		class="filters"
		onsubmit={(e) => {
			e.preventDefault();
			go({ search, page: null });
		}}
	>
		<label class="search"><Search size={16} /><input type="search" bind:value={search} placeholder={tx.search} /></label>
		<select value={status} onchange={(e) => go({ status: (e.currentTarget as HTMLSelectElement).value, page: null })}>
			<option value="">{tx.all}</option>
			{#each statuses as s (s)}<option value={s}>{tx.st[s] ?? s}</option>{/each}
		</select>
	</form>

	{#if items.length}
		<div class="scroll">
			<table>
				<thead>
					<tr>
						<th>{tx.cols.case}</th>
						<th>{tx.cols.created}</th>
						<th>{tx.cols.source}</th>
						<th>{tx.cols.status}</th>
						<th>{tx.cols.liveness}</th>
						<th>{tx.cols.match}</th>
						<th class="r">{tx.cols.score}</th>
						<th class="r">{tx.cols.tries}</th>
						<th>{tx.cols.reason}</th>
						<th></th>
					</tr>
				</thead>
				<tbody>
					{#each items as row (row.id)}
						<tr>
							<td class="mono">{row.case_reference ?? `${row.case_id.slice(0, 8)} · ${tx.noRef}`}</td>
							<td>{date(row.created_at)}</td>
							<td>{row.source === 'video' ? 'Vidéo' : 'Lien'}</td>
							<td><span class="pill {tone(row.status)}">{tx.st[row.status] ?? row.status}</span></td>
							<td>{#if row.liveness_result}<span class="pill {tone(row.liveness_result)}">{tx.st[row.liveness_result] ?? row.liveness_result}</span>{:else}—{/if}</td>
							<td>{#if row.match_result}<span class="pill {tone(row.match_result)}">{tx.st[row.match_result] ?? row.match_result}</span>{:else}—{/if}</td>
							<td class="r"><b>{pct(row.match_score)}</b></td>
							<td class="r">{row.submissions}/{row.max_submissions}</td>
							<td class="reason">{row.failure_reason ? (tx.reasons[row.failure_reason] ?? row.failure_reason) : ''}</td>
							<td class="r"><a href="/app/verifications/{row.case_id}">{tx.open}</a></td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		{#if pages > 1}
			<nav class="pager">
				<button type="button" disabled={pageNo <= 1} onclick={() => go({ page: pageNo - 1 })}><ChevronLeft size={16} /></button>
				<span>{tx.pageOf(pageNo, pages)}</span>
				<button type="button" disabled={pageNo >= pages} onclick={() => go({ page: pageNo + 1 })}><ChevronRight size={16} /></button>
			</nav>
		{/if}
	{:else}
		<p class="empty muted">{tx.empty}</p>
	{/if}
</section>

<style lang="scss">
	.head { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; flex-wrap: wrap; margin-bottom: 1.25rem;
		h1 { font-size: var(--fs-2xl, 1.6rem); } p { margin-top: 0.3rem; font-size: var(--fs-sm); }
	}
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 0.75rem; margin-bottom: 0.9rem;
		.stat { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 0.85rem 1rem; display: grid; gap: 0.2rem;
			span { font-size: var(--fs-xs); color: var(--fg-muted); font-weight: 600; } b { font-size: 1.5rem; }
			&.passed b { color: var(--success); } &.failed b { color: var(--danger); } &.review b { color: var(--warning); } &.pending b { color: var(--info); }
		}
	}
	.engine { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; font-size: var(--fs-sm); color: var(--success); margin-bottom: 0.9rem;
		&.bad { color: var(--danger); }
		.sep { color: var(--fg-subtle); } code { font-size: 0.78rem; color: var(--fg); } b { color: var(--fg); } small { color: var(--fg-muted); }
	}
	.how { display: flex; gap: 0.6rem; align-items: flex-start; font-size: var(--fs-sm); background: var(--primary-soft); color: var(--fg); padding: 0.8rem 1rem; border-radius: var(--radius); margin-bottom: 1.1rem;
		:global(svg) { color: var(--primary); flex-shrink: 0; margin-top: 0.1rem; }
	}
	.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1.1rem; box-shadow: var(--shadow-sm); display: grid; gap: 1rem; }
	.filters { display: flex; gap: 0.6rem; flex-wrap: wrap;
		.search { display: flex; align-items: center; gap: 0.4rem; flex: 1; min-width: 200px; height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); color: var(--fg-muted);
			input { border: 0; outline: 0; background: transparent; flex: 1; color: var(--fg); font: inherit; }
		}
		select { height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; }
	}
	.scroll { overflow-x: auto; }
	table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); min-width: 820px;
		th { text-align: left; font-size: var(--fs-xs); color: var(--fg-muted); font-weight: 700; padding: 0 0.6rem 0.6rem; border-bottom: 1px solid var(--border); white-space: nowrap; }
		td { padding: 0.65rem 0.6rem; border-bottom: 1px solid var(--border); white-space: nowrap; }
		.r { text-align: right; } .mono { font-family: var(--font-mono); font-size: 0.8rem; font-weight: 700; }
		.reason { color: var(--fg-muted); font-size: var(--fs-xs); white-space: normal; }
		a { font-weight: 700; }
	}
	.pill { display: inline-block; font-size: var(--fs-xs); font-weight: 700; padding: 0.15rem 0.6rem; border-radius: var(--radius-pill); background: var(--surface-3); color: var(--fg-muted);
		&.ok { background: var(--success-bg); color: var(--success); } &.ko { background: var(--danger-bg); color: var(--danger); }
		&.warn { background: var(--warning-bg); color: var(--warning); } &.info { background: var(--info-bg); color: var(--info); }
	}
	.pager { display: flex; justify-content: flex-end; align-items: center; gap: 0.6rem; font-size: var(--fs-sm);
		button { display: grid; place-items: center; width: 34px; height: 34px; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); &:disabled { opacity: 0.4; } }
	}
	.empty { text-align: center; padding: 2rem 0; }
	.btn { display: inline-flex; align-items: center; gap: 0.4rem; height: 40px; padding: 0 1rem; border-radius: var(--radius-sm); font-weight: 700; font-size: var(--fs-sm); text-decoration: none;
		&.primary { background: var(--primary); color: var(--primary-fg); &:hover { background: var(--primary-hover); text-decoration: none; } }
	}
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); margin-bottom: 1rem; }
</style>
