<script lang="ts">
	import { enhance } from '$app/forms';
	import { invalidateAll } from '$app/navigation';
	import { onDestroy } from 'svelte';
	import { ArrowLeft, CheckCircle2, CircleAlert, CircleHelp, ExternalLink, FileText, RefreshCw, TriangleAlert, Upload, XCircle } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { kybText, DOC_TYPES } from '$lib/components/kyb/kybText';

	let { data, form } = $props();
	const i18n = getI18n();
	const tx = $derived(kybText(i18n.locale));
	const c = $derived(data.item);
	const can = (a: string) => (c.allowed_actions ?? []).includes(a);
	let busy = $state(false);

	// Rafraîchit tant que l'analyse automatique tourne.
	let timer: ReturnType<typeof setInterval> | null = null;
	$effect(() => {
		if (c.status === 'processing' && !timer) timer = setInterval(() => invalidateAll(), 2500);
		if (c.status !== 'processing' && timer) { clearInterval(timer); timer = null; }
	});
	onDestroy(() => timer && clearInterval(timer));

	const dt = (iso: string) => new Date(iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`).toLocaleString(i18n.locale === 'en' ? 'en-GB' : 'fr-FR', { dateStyle: 'medium', timeStyle: 'short' });
	const tone = (s: string) => (s === 'done' ? 'ok' : s === 'failed' ? 'ko' : s === 'processing' ? 'info' : 'warn');
	const size = (b: number) => (b > 1048576 ? `${(b / 1048576).toFixed(1)} Mo` : `${Math.max(1, Math.round(b / 1024))} Ko`);
	const docUrl = (docId: string) => `/api/v1/kyb/cases/${c.id}/documents/${docId}/content`;
	const submit = () => {
		busy = true;
		return async ({ update, result }: any) => {
			await update({ reset: result.type === 'success' });
			busy = false;
		};
	};
	const info = (fields: [string, any][]) => fields.filter(([, v]) => v);
</script>

<svelte:head><title>{c.company_name} · KYB</title></svelte:head>

<a class="back" href="/app/kyb"><ArrowLeft size={16} />{tx.back}</a>

<header class="head">
	<div>
		<h1>{c.company_name}</h1>
		<p class="muted">{c.registration_number} · {c.country_code}{#if c.reference} · {c.reference}{/if}</p>
	</div>
	<div class="badges">
		<span class="pill {tone(c.status)}">{tx.st[c.status] ?? c.status}</span>
	</div>
</header>

{#if form?.error}<p class="msg err" role="alert">{form.error}</p>{/if}
{#if c.status === 'processing'}<p class="msg info"><RefreshCw size={15} class="spin" />{tx.processing}</p>{/if}
{#if c.missing_documents?.length}
	<p class="msg warn"><TriangleAlert size={15} />{tx.missing} : {c.missing_documents.map((d: string) => tx.docs[d]?.replace(' *', '') ?? d).join(', ')}</p>
{/if}

<div class="layout">
	<div class="main">
		<section class="card">
			<h2>{tx.company}</h2>
			<dl>
				{#each info([['legal_form', c.legal_form], ['tax_id', c.tax_id], ['incorporation_date', c.incorporation_date], ['address', c.address], ['website', c.website], ['contact_email', c.contact_email]]) as [k, val] (k)}
					<div><dt>{tx.fields[k]}</dt><dd>{val}</dd></div>
				{/each}
			</dl>
			{#if c.directors?.length || c.ubos?.length}
				<div class="people">
					{#if c.directors?.length}
						<div><h3>{tx.directors}</h3><ul>{#each c.directors as p, i (i)}<li><b>{p.full_name}</b>{#if p.role} · {p.role}{/if}{#if p.nationality} · {p.nationality}{/if}</li>{/each}</ul></div>
					{/if}
					{#if c.ubos?.length}
						<div><h3>{tx.ubos}</h3><ul>{#each c.ubos as p, i (i)}<li><b>{p.full_name}</b>{#if p.ownership_pct != null} · {p.ownership_pct} %{/if}{#if p.nationality} · {p.nationality}{/if}</li>{/each}</ul></div>
					{/if}
				</div>
			{/if}
		</section>

		<section class="card">
			<h2>{tx.documents}</h2>
			<ul class="docs">
				{#each c.documents as d (d.id)}
					<li>
						<FileText size={18} />
						<div><b>{tx.docs[d.doc_type]?.replace(' *', '') ?? d.doc_type}</b><small>{d.filename} · {size(d.size_bytes)}</small></div>
						<a href={docUrl(d.id)} target="_blank" rel="noopener">{tx.open}<ExternalLink size={14} /></a>
					</li>
				{/each}
			</ul>
			{#if can('add_documents')}
				<details>
					<summary><Upload size={15} />{tx.addDocs}</summary>
					<form method="POST" action="?/documents" enctype="multipart/form-data" use:enhance={submit} class="add">
						{#each DOC_TYPES as t (t)}
							<label>{tx.docs[t].replace(' *', '')}<input type="file" name={t} accept="application/pdf,image/jpeg,image/png" multiple={t === 'other'} /></label>
						{/each}
						<button class="btn" disabled={busy}>{tx.addDocsBtn}</button>
					</form>
				</details>
			{/if}
		</section>

		<section class="card">
			<h2>{tx.extracted}</h2>
			{#if c.extracted?.scores}
				<div class="scores">
					{#each [[tx.scoreOverall, c.extracted.scores.overall_match_pct], [tx.scoreName, c.extracted.scores.name_match_pct], [tx.scoreNumber, c.extracted.scores.registration_number_match_pct]] as [label, pct] (label)}
						<div class="score"><span>{label}</span><b>{pct} %</b><i style="--w: {pct}%"></i></div>
					{/each}
				</div>
				{@const d = c.extracted.detected ?? {}}
				{#if d.registration_numbers?.length || d.tax_ids?.length || d.dates?.length}
					<dl>
						{#if d.registration_numbers?.length}<div><dt>{tx.detectedRegs}</dt><dd>{d.registration_numbers.join(', ')}</dd></div>{/if}
						{#if d.tax_ids?.length}<div><dt>{tx.detectedTax}</dt><dd>{d.tax_ids.join(', ')}</dd></div>{/if}
						{#if d.dates?.length}<div><dt>{tx.detectedDates}</dt><dd>{d.dates.join(', ')}</dd></div>{/if}
					</dl>
				{:else}
					<p class="muted">{tx.nothingDetected}</p>
				{/if}
				{#if c.extracted.text_excerpt}<details><summary>{tx.textExcerpt}</summary><pre class="excerpt">{c.extracted.text_excerpt}</pre></details>{/if}
			{:else}
				<p class="muted">{c.status === 'processing' ? tx.processing : tx.nothingDetected}</p>
			{/if}
		</section>

		<section class="card">
			<div class="row"><h2>{tx.checks}</h2>
				{#if can('reanalyze')}<form method="POST" action="?/reanalyze" use:enhance={submit}><button class="btn sm" disabled={busy}><RefreshCw size={14} /></button></form>{/if}
			</div>
			<ul class="checks">
				{#each c.checks as ch (ch.type)}
					<li class={ch.status}>
						{#if ch.status === 'passed'}<CheckCircle2 size={18} />{:else if ch.status === 'failed'}<XCircle size={18} />{:else if ch.status === 'warning'}<CircleAlert size={18} />{:else}<CircleHelp size={18} />{/if}
						<div>
							<b>{tx.checkNames[ch.type] ?? ch.type}</b>
							{#if ch.details?.overall_match_pct != null}<small>{tx.scoreOverall} : {ch.details.overall_match_pct} %</small>{/if}
							{#if ch.details?.reason === 'no_text'}<small>{tx.noText}</small>{/if}
							{#if ch.details?.missing?.length}<small>{ch.details.missing.map((m: string) => tx.docs[m]?.replace(' *', '') ?? m).join(', ')}</small>{/if}
						</div>
						<span>{tx.cst[ch.status] ?? ch.status}</span>
					</li>
				{:else}
					<li class="inconclusive"><CircleHelp size={18} /><div><b>{tx.processing}</b></div></li>
				{/each}
			</ul>
			{#if c.flags?.length}
				<h3>{tx.flags}</h3>
				<ul class="flags">{#each c.flags as f (f.code)}<li class={f.severity}><TriangleAlert size={15} />{f.message}</li>{/each}</ul>
			{/if}
		</section>
	</div>

	<aside class="side">
		<section class="card">
			<h2>{tx.result}</h2>
			<p><span class="pill {tone(c.status)}">{tx.st[c.status] ?? c.status}</span></p>
			{#if c.status === 'done'}<p class="muted hint">{tx.resultText}</p>{/if}
		</section>

		<section class="card">
			<h2>{tx.history}</h2>
			<ol class="events">
				{#each [...(c.events ?? [])].reverse() as e, i (i)}
					<li><b>{tx.events[e.type] ?? e.type}</b><small>{dt(e.at)}{#if e.actor} · {e.actor}{/if}</small>{#if e.details?.reason || e.details?.message}<em>{e.details.reason ?? e.details.message}</em>{/if}</li>
				{/each}
			</ol>
		</section>
	</aside>
</div>

<style lang="scss">
	.back { display: inline-flex; align-items: center; gap: 0.3rem; font-size: var(--fs-sm); color: var(--fg-muted); margin-bottom: 0.8rem; }
	.head { display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem; h1 { font-size: var(--fs-2xl, 1.6rem); } p { font-size: var(--fs-sm); margin-top: 0.25rem; } }
	.badges { display: flex; gap: 0.4rem; align-items: flex-start; flex-wrap: wrap; }
	.pill { display: inline-block; font-size: var(--fs-xs); font-weight: 700; padding: 0.2rem 0.65rem; border-radius: var(--radius-pill); background: var(--surface-3); color: var(--fg-muted);
		&.ok { background: var(--success-bg); color: var(--success); } &.ko { background: var(--danger-bg); color: var(--danger); } &.warn { background: var(--warning-bg); color: var(--warning); } &.info { background: var(--info-bg); color: var(--info); }
	}
	.msg { display: flex; align-items: center; gap: 0.45rem; padding: 0.65rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); margin-bottom: 0.8rem;
		&.err { color: var(--danger); background: var(--danger-bg); } &.ok { color: var(--success); background: var(--success-bg); } &.warn { color: var(--warning); background: var(--warning-bg); } &.info { color: var(--info); background: var(--info-bg); }
	}
	.layout { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 1rem; align-items: start; @media (max-width: 980px) { grid-template-columns: 1fr; } }
	.main, .side { display: grid; gap: 1rem; }
	.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1.1rem; box-shadow: var(--shadow-sm); display: grid; gap: 0.75rem;
		h2 { font-size: var(--fs-lg, 1.05rem); } h3 { font-size: var(--fs-xs); color: var(--fg-muted); text-transform: uppercase; letter-spacing: 0.04em; }
	}
	.row { display: flex; justify-content: space-between; align-items: center; }
	dl { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0.7rem; dt { font-size: var(--fs-xs); color: var(--fg-muted); font-weight: 700; } dd { font-size: var(--fs-sm); word-break: break-word; } }
	.people { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; ul { list-style: none; padding: 0; margin: 0.4rem 0 0; display: grid; gap: 0.3rem; font-size: var(--fs-sm); } }
	.docs { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.5rem;
		li { display: flex; align-items: center; gap: 0.7rem; padding: 0.65rem 0.75rem; border: 1px solid var(--border); border-radius: var(--radius); color: var(--fg-muted);
			div { flex: 1; min-width: 0; b { display: block; color: var(--fg); font-size: var(--fs-sm); } small { font-size: var(--fs-xs); overflow-wrap: anywhere; } }
			a { display: inline-flex; align-items: center; gap: 0.25rem; font-size: var(--fs-sm); font-weight: 700; }
		}
	}
	details summary { display: inline-flex; align-items: center; gap: 0.35rem; cursor: pointer; color: var(--primary); font-weight: 700; font-size: var(--fs-sm); }
	.add { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.6rem; margin-top: 0.7rem;
		label { display: grid; gap: 0.25rem; font-size: var(--fs-xs); font-weight: 700; color: var(--fg-muted); }
		input { font-size: var(--fs-xs); } .btn { grid-column: 1 / -1; justify-self: start; }
	}
	.checks { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.45rem;
		li { display: flex; align-items: center; gap: 0.6rem; padding: 0.55rem 0.7rem; border-radius: var(--radius-sm); background: var(--surface-2);
			div { flex: 1; b { font-size: var(--fs-sm); } small { display: block; font-size: var(--fs-xs); color: var(--fg-muted); } }
			span { font-size: var(--fs-xs); font-weight: 700; }
			&.passed { color: var(--success); } &.failed { color: var(--danger); } &.warning { color: var(--warning); } &.inconclusive { color: var(--fg-muted); }
			div b { color: var(--fg); }
		}
	}
	.flags { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.35rem; li { display: flex; gap: 0.4rem; align-items: center; font-size: var(--fs-sm); &.high { color: var(--danger); } &.medium { color: var(--warning); } &.low { color: var(--fg-muted); } } }
	.hint { font-size: var(--fs-xs); }
	.scores { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 0.8rem; }
	.score { position: relative; display: grid; gap: 0.15rem; padding: 0.7rem 0.8rem 0.9rem; border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; span { font-size: var(--fs-xs); color: var(--fg-muted); font-weight: 700; } b { font-size: var(--fs-xl, 1.4rem); } i { position: absolute; left: 0; bottom: 0; height: 4px; width: var(--w); background: var(--success); } }
	.excerpt { white-space: pre-wrap; font-size: var(--fs-xs); background: var(--surface-2); padding: 0.7rem; border-radius: var(--radius-sm); max-height: 240px; overflow: auto; }
	.decide { display: grid; gap: 0.6rem; label { display: grid; gap: 0.3rem; font-size: var(--fs-xs); font-weight: 700; color: var(--fg-muted); }
		textarea { padding: 0.6rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; font-size: var(--fs-sm); resize: vertical; }
	}
	.btns { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
	.btn { display: inline-flex; align-items: center; justify-content: center; gap: 0.35rem; height: 40px; padding: 0 0.9rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font-weight: 700; font-size: var(--fs-sm); cursor: pointer;
		&.sm { height: 32px; padding: 0 0.6rem; } &.ok { background: var(--success); border-color: var(--success); color: #fff; } &.ko { background: var(--danger); border-color: var(--danger); color: #fff; } &.ghost { border-style: dashed; }
		&:disabled { opacity: 0.5; cursor: not-allowed; }
	}
	blockquote { margin: 0; padding: 0.6rem 0.8rem; border-left: 3px solid var(--border-strong); background: var(--surface-2); font-size: var(--fs-sm); }
	.events { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.6rem; li { display: grid; gap: 0.1rem; padding-left: 0.8rem; border-left: 2px solid var(--border); b { font-size: var(--fs-sm); } small { font-size: var(--fs-xs); color: var(--fg-muted); } em { font-size: var(--fs-xs); } } }
	:global(.spin) { animation: spin 1s linear infinite; }
	@keyframes spin { to { transform: rotate(360deg); } }
</style>
