<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { Building, ChevronLeft, ChevronRight, FilePlus2, Search } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { can } from '$lib/config/permissions';
	import { kybText } from '$lib/components/kyb/kybText';

	let { data } = $props();
	const i18n = getI18n();
	const tx = $derived(kybText(i18n.locale));
	const pages = $derived(Math.max(1, Math.ceil(data.total / data.pageSize)));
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
	const date = (iso: string) => new Date(iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`).toLocaleDateString(i18n.locale === 'en' ? 'en-GB' : 'fr-FR', { day: '2-digit', month: 'short', year: 'numeric' });
	const tone = (s: string) => (s === 'approved' ? 'ok' : s === 'rejected' ? 'ko' : s === 'processing' ? 'info' : 'warn');
</script>

<svelte:head><title>KYB · IZI LENS</title></svelte:head>

<header class="head">
	<div>
		<h1>{tx.title}</h1>
		<p class="muted">{tx.subtitle}</p>
	</div>
	{#if can(data.user.role, 'cases:create')}<a class="btn primary" href="/app/kyb/new"><FilePlus2 size={16} />{tx.newCase}</a>{/if}
</header>

{#if data.stats}
	<div class="stats">
		{#each ['total', 'manual_review', 'action_required', 'approved', 'rejected'] as const as k (k)}
			<button type="button" class="stat {k}" onclick={() => go({ status: k === 'total' ? null : k, page: null })}><span>{tx.stats[k]}</span><b>{data.stats[k] ?? 0}</b></button>
		{/each}
	</div>
{/if}

{#if data.error}<p class="err" role="alert">{data.error}</p>{/if}

<section class="card">
	<form class="filters" onsubmit={(e) => { e.preventDefault(); go({ search, page: null }); }}>
		<label class="search"><Search size={16} /><input type="search" bind:value={search} placeholder={tx.search} /></label>
		<select value={status} onchange={(e) => go({ status: (e.currentTarget as HTMLSelectElement).value, page: null })}>
			<option value="">{tx.all}</option>
			{#each Object.keys(tx.st) as s (s)}<option value={s}>{tx.st[s]}</option>{/each}
		</select>
	</form>

	{#if data.items.length}
		<div class="scroll">
			<table>
				<thead>
					<tr><th>{tx.cols.company}</th><th>{tx.cols.number}</th><th>{tx.cols.country}</th><th>{tx.cols.status}</th><th>{tx.cols.risk}</th><th class="r">{tx.cols.docs}</th><th>{tx.cols.created}</th></tr>
				</thead>
				<tbody>
					{#each data.items as row (row.id)}
						<tr onclick={() => goto(`/app/kyb/${row.id}`)}>
							<td><a href="/app/kyb/{row.id}"><b>{row.company_name}</b></a>{#if row.reference}<small>{row.reference}</small>{/if}</td>
							<td class="mono">{row.registration_number}</td>
							<td>{row.country_code}</td>
							<td><span class="pill {tone(row.status)}">{tx.st[row.status] ?? row.status}</span></td>
							<td>{#if row.risk_level}<span class="pill {row.risk_level === 'high' ? 'ko' : row.risk_level === 'medium' ? 'warn' : 'ok'}">{tx.risk[row.risk_level]}</span>{:else}—{/if}</td>
							<td class="r">{row.documents_count}</td>
							<td>{date(row.created_at)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		{#if pages > 1}
			<nav class="pager">
				<button type="button" disabled={data.pageNo <= 1} onclick={() => go({ page: data.pageNo - 1 })}><ChevronLeft size={16} /></button>
				<span>{data.pageNo} / {pages}</span>
				<button type="button" disabled={data.pageNo >= pages} onclick={() => go({ page: data.pageNo + 1 })}><ChevronRight size={16} /></button>
			</nav>
		{/if}
	{:else}
		<div class="empty"><Building size={34} /><p>{tx.empty}</p>{#if can(data.user.role, 'cases:create')}<a class="btn primary" href="/app/kyb/new">{tx.newCase}</a>{/if}</div>
	{/if}
</section>

<style lang="scss">
	.head { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; flex-wrap: wrap; margin-bottom: 1.25rem; h1 { font-size: var(--fs-2xl, 1.6rem); } p { margin-top: 0.3rem; font-size: var(--fs-sm); } }
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 0.75rem; margin-bottom: 1rem;
		.stat { text-align: left; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 0.85rem 1rem; display: grid; gap: 0.2rem; cursor: pointer; color: var(--fg);
			span { font-size: var(--fs-xs); color: var(--fg-muted); font-weight: 600; } b { font-size: 1.5rem; }
			&.approved b { color: var(--success); } &.rejected b { color: var(--danger); } &.manual_review b, &.action_required b { color: var(--warning); }
			&:hover { border-color: var(--primary); }
		}
	}
	.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1.1rem; box-shadow: var(--shadow-sm); display: grid; gap: 1rem; }
	.filters { display: flex; gap: 0.6rem; flex-wrap: wrap;
		.search { display: flex; align-items: center; gap: 0.4rem; flex: 1; min-width: 200px; height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); color: var(--fg-muted); input { border: 0; outline: 0; background: transparent; flex: 1; color: var(--fg); font: inherit; } }
		select { height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; }
	}
	.scroll { overflow-x: auto; }
	table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); min-width: 760px;
		th { text-align: left; font-size: var(--fs-xs); color: var(--fg-muted); font-weight: 700; padding: 0 0.6rem 0.6rem; border-bottom: 1px solid var(--border); white-space: nowrap; }
		td { padding: 0.7rem 0.6rem; border-bottom: 1px solid var(--border); small { display: block; color: var(--fg-muted); font-size: var(--fs-xs); } a { color: var(--fg); } }
		tbody tr { cursor: pointer; &:hover { background: var(--surface-2); } }
		.r { text-align: right; } .mono { font-family: var(--font-mono); font-size: 0.8rem; }
	}
	.pill { display: inline-block; font-size: var(--fs-xs); font-weight: 700; padding: 0.15rem 0.6rem; border-radius: var(--radius-pill); background: var(--surface-3); color: var(--fg-muted);
		&.ok { background: var(--success-bg); color: var(--success); } &.ko { background: var(--danger-bg); color: var(--danger); } &.warn { background: var(--warning-bg); color: var(--warning); } &.info { background: var(--info-bg); color: var(--info); }
	}
	.pager { display: flex; justify-content: flex-end; align-items: center; gap: 0.6rem; font-size: var(--fs-sm); button { display: grid; place-items: center; width: 34px; height: 34px; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); &:disabled { opacity: 0.4; } } }
	.empty { display: grid; justify-items: center; gap: 0.7rem; padding: 2.5rem 0; color: var(--fg-muted); }
	.btn { display: inline-flex; align-items: center; gap: 0.4rem; height: 40px; padding: 0 1rem; border-radius: var(--radius-sm); font-weight: 700; font-size: var(--fs-sm); text-decoration: none; &.primary { background: var(--primary); color: var(--primary-fg); &:hover { text-decoration: none; background: var(--primary-hover); } } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); margin-bottom: 1rem; }
</style>
