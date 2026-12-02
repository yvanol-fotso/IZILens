<script lang="ts">
	import { Search } from '@lucide/svelte';
	import { page } from '$app/state';
	import { getI18n } from '$lib/i18n/index.svelte';

	/** Filtres des files de traitement (formulaire GET : fonctionne sans JavaScript). */
	let { statuses, orgs = [], placeholder }: { statuses: { value: string; label: string }[]; orgs?: { id: string; name: string }[]; placeholder: string } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const sp = $derived(page.url.searchParams);
</script>

<form method="GET" class="f" role="search">
	<label class="s"><Search size={16} /><input type="search" name="search" value={sp.get('search') ?? ''} {placeholder} /></label>
	<select name="status" value={sp.get('status') ?? ''} aria-label={en ? 'Status' : 'Statut'}>
		<option value="">{en ? 'All statuses' : 'Tous les statuts'}</option>
		{#each statuses as s (s.value)}<option value={s.value}>{s.label}</option>{/each}
	</select>
	{#if orgs.length}
		<select name="organization_id" value={sp.get('organization_id') ?? ''} aria-label={en ? 'Organization' : 'Organisation'}>
			<option value="">{en ? 'All organizations' : 'Toutes les organisations'}</option>
			{#each orgs as o (o.id)}<option value={o.id}>{o.name}</option>{/each}
		</select>
	{/if}
	<button type="submit">{en ? 'Filter' : 'Filtrer'}</button>
	<a href={page.url.pathname}>{en ? 'Reset' : 'Réinitialiser'}</a>
</form>

<style lang="scss">
	.f { display: flex; gap: 0.6rem; flex-wrap: wrap; align-items: center; padding: 1rem 1.2rem; border-bottom: 1px solid var(--border); }
	.s { display: flex; align-items: center; gap: 0.4rem; flex: 1; min-width: 200px; height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); color: var(--fg-muted); input { border: 0; outline: 0; background: transparent; flex: 1; color: var(--fg); font: inherit; } }
	select { height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; max-width: 220px; }
	button { height: 40px; padding: 0 1rem; border: 0; border-radius: var(--radius-sm); background: var(--primary); color: var(--primary-fg); font-weight: 700; cursor: pointer; }
	a { font-size: var(--fs-sm); color: var(--fg-muted); }
</style>
