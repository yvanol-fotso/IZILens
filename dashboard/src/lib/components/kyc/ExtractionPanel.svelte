<script lang="ts">
	import { Braces, Check, Copy, Download, UserRound, Users } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { kycText } from './kycText';

	interface Field {
		value: string | null;
		normalized: string | null;
		score: number | null;
		method: string | null;
		valid: boolean;
	}
	interface CheckRow {
		check_type: string;
		status: string;
		is_required: boolean;
		details: Record<string, unknown>;
	}
	export interface ExtractionCase {
		id: string;
		reference?: string | null;
		status: string;
		document_type: string;
		country_code?: string;
		ocr_confidence?: number | null;
		extracted?: Record<string, Field> | null;
		extracted_data?: Record<string, unknown> | null;
		other_data?: { fields?: Record<string, { value: string; score: number }>; mrz?: Record<string, any> | null; lines?: { text: string; score: number }[] } | null;
		portrait?: { status?: string; score?: number | null; image?: string | null } | null;
		checks?: CheckRow[];
		flags?: { code: string; severity: string; message: string; document_types?: string[]; references?: string[] }[];
	}

	let { kyc, result = null }: { kyc: ExtractionCase; result?: Record<string, unknown> | null } = $props();
	const i18n = getI18n();
	const tx = $derived(kycText(i18n.locale));
	let showJson = $state(false);
	let copied = $state(false);

	const ORDER = ['surname', 'given_names', 'date_of_birth', 'place_of_birth', 'sex', 'height', 'profession', 'date_of_expiry'];
	const rows = $derived(
		kyc.extracted
			? [...ORDER.filter((k) => k in kyc.extracted!), ...Object.keys(kyc.extracted).filter((k) => !ORDER.includes(k))].map((k) => ({
					key: k,
					...kyc.extracted![k]
				}))
			: []
	);
	// Dernier résultat de chaque contrôle
	const latestChecks = $derived.by(() => {
		const map = new Map<string, CheckRow>();
		for (const c of kyc.checks ?? []) map.set(c.check_type, c);
		return [...map.values()];
	});
	const extraRows = $derived(Object.entries(kyc.other_data?.fields ?? {}).map(([key, v]) => ({ key, ...v })));
	const freeLines = $derived(kyc.other_data?.lines ?? []);
	const shownChecks = $derived(latestChecks.filter((c) => c.check_type !== 'known_identity'));
	function docLabel(type: string) {
		const translated = i18n.t(`docTypes.${type}`);
		if (translated !== `docTypes.${type}`) return translated;
		const parts = /^(cni|id|passport|residence)_([a-z]{2})$/.exec(type);
		return parts ? `${tx.docKinds[parts[1]]} (${parts[2].toUpperCase()})` : type;
	}
	const known = $derived((kyc.flags ?? []).find((f) => f.code === 'IDENTITY_ALREADY_REGISTERED') ?? null);
	const knownDetail = $derived.by(() => {
		if (!known) return '';
		const labels = (known.document_types ?? []).map(docLabel);
		const refs = known.references?.length ? ` (${tx.knownReference} ${known.references.join(', ')})` : '';
		return `${labels.join(', ')}${refs}`;
	});
	// Sortie officielle du backend (GET /kyc/cases/{id}/result) ; reconstruction locale en secours.
	const output = $derived(
		result ? JSON.stringify(result, null, 2) : JSON.stringify(
			{
				case_id: kyc.id,
				reference: kyc.reference ?? null,
				country: kyc.country_code,
				document_type: kyc.document_type,
				status: kyc.status,
				ocr_confidence: kyc.ocr_confidence ?? null,
				portrait: kyc.portrait ? { status: kyc.portrait.status, score: kyc.portrait.score ?? null } : null,
				data: kyc.extracted_data ?? {},
				fields: kyc.extracted ?? {},
				checks: Object.fromEntries(latestChecks.map((c) => [c.check_type, c.status])),
				flags: (kyc.flags ?? []).map((f) => ({ code: f.code, severity: f.severity }))
			},
			null,
			2
		)
	);

	async function copy() {
		try {
			await navigator.clipboard.writeText(output);
		} catch {
			// Presse-papiers indisponible (http sur IP du réseau) : méthode de secours.
			const area = document.createElement('textarea');
			area.value = output;
			area.style.position = 'fixed';
			area.style.opacity = '0';
			document.body.appendChild(area);
			area.select();
			document.execCommand('copy');
			area.remove();
		}
		copied = true;
		setTimeout(() => (copied = false), 1500);
	}
	function download() {
		const blob = new Blob([output], { type: 'application/json' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `kyc-${kyc.reference ?? kyc.id}.json`;
		a.click();
		setTimeout(() => URL.revokeObjectURL(url), 1000);
	}
	const pct = (v: number | null | undefined) => (v == null ? '—' : `${Math.round(v * 100)} %`);
	const tone = (s: string) => (s === 'passed' ? 'ok' : s === 'failed' || s === 'error' ? 'ko' : s === 'inconclusive' ? 'warn' : 'muted');
	// La photo du document n'est plus renvoyée au client : le bloc ne reste que s'il a quelque chose à dire.
	const showPortrait = $derived(!!kyc.portrait?.image || kyc.portrait?.status !== 'found');
</script>

<section class="card">
	<header>
		<div>
			<h2>{tx.extraction}</h2>
			<p class="muted">{tx.extractionHint}</p>
		</div>
		<button type="button" class="ghost" onclick={() => (showJson = !showJson)}>
			<Braces size={16} />{tx.jsonOutput} · {showJson ? tx.hide : tx.show}
		</button>
	</header>

	{#if known}
		<div class="known" role="status">
			<Users size={18} />
			<div><b>{tx.knownIdentity}</b><small>{tx.knownIdentityHint} {knownDetail}</small></div>
		</div>
	{/if}

	<div class="body" class:solo={!showPortrait}>
		{#if showPortrait}
			<figure class="portrait">
				{#if kyc.portrait?.image}
					<img src={kyc.portrait.image} alt={tx.portrait} />
				{:else}
					<div class="ph"><UserRound size={42} /></div>
				{/if}
				<figcaption>
					<b>{tx.portrait}</b>
					{#if kyc.portrait?.status === 'not_found'}<small>{tx.portraitMissing}</small>
					{:else if kyc.portrait?.status === 'engine_unavailable' || kyc.portrait?.status === 'error'}<small>{tx.portraitEngine}</small>
					{:else if kyc.portrait?.score != null}<small>{tx.confidence} {pct(kyc.portrait.score)}</small>{/if}
				</figcaption>
			</figure>
		{/if}

		<div class="fields">
			{#if rows.length}
				<table>
					<thead><tr><th>{tx.field}</th><th>{tx.value}</th><th class="r">{tx.confidence}</th></tr></thead>
					<tbody>
						{#each rows as r (r.key)}
							<tr class:bad={r.value != null && !r.valid}>
								<td>{tx.fields[r.key] ?? r.key}</td>
								<td class="v">{r.normalized ?? r.value ?? '—'}{#if r.method === 'inferred'}<span class="tag">~</span>{/if}</td>
								<td class="r"><span class="score" class:low={(r.score ?? 1) < 0.9}>{pct(r.score)}</span></td>
							</tr>
						{/each}
					</tbody>
				</table>
			{:else}
				<p class="muted">{tx.noData}</p>
			{/if}

			{#if extraRows.length || freeLines.length}
				<h3>{tx.otherData}</h3>
				<p class="muted small">{tx.otherDataHint}</p>
				{#if extraRows.length}
					<table>
						<tbody>
							{#each extraRows as r (r.key)}
								<tr><td>{tx.extraFields[r.key] ?? r.key}</td><td class="v">{r.value}</td><td class="r"><span class="score" class:low={(r.score ?? 1) < 0.9}>{pct(r.score)}</span></td></tr>
							{/each}
						</tbody>
					</table>
				{/if}
				{#if freeLines.length}
					<details class="free"><summary>{tx.freeText} ({freeLines.length})</summary>
						<ul>{#each freeLines as l, i (i)}<li>{l.text}<em>{pct(l.score)}</em></li>{/each}</ul>
					</details>
				{/if}
			{/if}

			{#if shownChecks.length}
				<h3>{tx.checks}</h3>
				<ul class="checks">
					{#each shownChecks as c (c.check_type)}
						<li><span class="dot {tone(c.status)}"></span>{tx.checkNames[c.check_type] ?? c.check_type}<em>{tx.st[c.status] ?? c.status}</em></li>
					{/each}
				</ul>
			{/if}
		</div>
	</div>

	{#if showJson}
		<div class="json">
			<div class="tools">
				<button type="button" class="copy" onclick={copy}>
					{#if copied}<Check size={14} />{tx.copied}{:else}<Copy size={14} />{tx.copy}{/if}
				</button>
				<button type="button" class="copy" onclick={download}><Download size={14} />.json</button>
			</div>
			<pre>{output}</pre>
		</div>
	{/if}
</section>

<style lang="scss">
	.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1.4rem; display: grid; gap: 1.2rem; box-shadow: var(--shadow-sm); }
	header { display: flex; justify-content: space-between; gap: 1rem; align-items: flex-start; flex-wrap: wrap; h2 { font-size: var(--fs-lg); } p { font-size: var(--fs-sm); margin-top: 0.25rem; } }
	.ghost { display: inline-flex; align-items: center; gap: 0.4rem; border: 1px solid var(--border-strong); background: var(--surface); border-radius: var(--radius-sm); padding: 0.45rem 0.8rem; font-size: var(--fs-xs); font-weight: 700; color: var(--fg); &:hover { background: var(--surface-2); } }
	.known { display: flex; gap: 0.8rem; align-items: center; padding: 0.8rem 1rem; border-radius: var(--radius); background: var(--info-bg); color: var(--info);
		div { display: grid; } small { color: var(--fg-muted); } :global(svg) { flex-shrink: 0; }
	}
	.body { display: grid; grid-template-columns: 200px minmax(0, 1fr); gap: 1.4rem; @media (max-width: 720px) { grid-template-columns: 1fr; } &.solo { grid-template-columns: 1fr; } }
	.portrait { margin: 0; display: grid; gap: 0.6rem; align-content: start;
		img, .ph { width: 100%; aspect-ratio: 3 / 4; object-fit: cover; border-radius: var(--radius); border: 1px solid var(--border); background: var(--surface-2); }
		.ph { display: grid; place-items: center; color: var(--fg-subtle); }
		figcaption { display: grid; gap: 0.15rem; font-size: var(--fs-sm); small { color: var(--fg-muted); font-size: var(--fs-xs); } }
	}
	table { width: 100%; font-size: var(--fs-sm);
		th { text-align: left; font-size: var(--fs-xs); color: var(--fg-muted); font-weight: 700; padding: 0 0.5rem 0.5rem; border-bottom: 1px solid var(--border); }
		td { padding: 0.6rem 0.5rem; border-bottom: 1px solid var(--border); }
		.v { font-weight: 700; font-family: var(--font-mono); font-size: 0.85rem; }
		.r { text-align: right; }
		tr.bad .v { color: var(--danger); }
	}
	.small { font-size: var(--fs-xs); margin: 0.2rem 0 0.6rem; }
	.free { margin-top: 0.8rem; font-size: var(--fs-sm); summary { cursor: pointer; font-weight: 700; color: var(--fg-muted); } ul { list-style: none; padding: 0.5rem 0 0; margin: 0; display: grid; gap: 0.25rem; } li { display: flex; justify-content: space-between; gap: 1rem; font-family: var(--font-mono); font-size: 0.82rem; } em { color: var(--fg-subtle); font-style: normal; } }
	.tag { margin-left: 0.35rem; color: var(--warning); font-weight: 800; }
	.score { font-size: var(--fs-xs); font-weight: 700; color: var(--success); &.low { color: var(--warning); } }
	h3 { font-size: var(--fs-sm); margin: 1.2rem 0 0.5rem; }
	.checks { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 0.4rem 1rem; font-size: var(--fs-sm);
		li { display: flex; align-items: center; gap: 0.5rem; em { margin-left: auto; font-style: normal; color: var(--fg-muted); font-size: var(--fs-xs); } }
	}
	.dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; background: var(--fg-subtle);
		&.ok { background: var(--success); } &.ko { background: var(--danger); } &.warn { background: var(--warning); }
	}
	.json { position: relative;
		pre { margin: 0; max-height: 420px; overflow: auto; background: #071b35; color: #cfe3ff; padding: 1rem; border-radius: var(--radius); font-size: 0.8rem; line-height: 1.5; }
		.tools { position: absolute; top: 0.6rem; right: 0.6rem; display: flex; gap: 0.4rem; }
		.copy { display: inline-flex; align-items: center; gap: 0.3rem; background: rgb(255 255 255 / 0.1); color: #fff; border: 0; border-radius: var(--radius-xs); padding: 0.3rem 0.6rem; font-size: var(--fs-xs); font-weight: 700; }
	}
</style>
