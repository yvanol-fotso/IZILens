<script lang="ts">
	import { Bell, Building, FileCheck2, ScanFace } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Card, EmptyState, PageHeader } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const icons = { kyc: FileCheck2, kyb: Building, liveness: ScanFace } as Record<string, typeof Bell>;
	const kind = (k: string) => ({ kyc: L('Nouvelle demande KYC', 'New KYC request'), kyb: L('Nouvelle demande KYB', 'New KYB request'), liveness: L('Liveness à revoir', 'Liveness to review') })[k] ?? k;
</script>

<svelte:head><title>Notifications · Kafintech</title></svelte:head>
<PageHeader title={L('Notifications', 'Notifications')} subtitle={L('Demandes KYC, KYB et liveness en attente de traitement.', 'KYC, KYB and liveness requests awaiting processing.')} />
<Card padded={false}>
	{#if data.feed.items.length === 0}
		<EmptyState icon={Bell} title={L('Tout est à jour', 'All caught up')} description={L('Aucune demande en attente.', 'No pending request.')} />
	{:else}
		<ul>
			{#each data.feed.items as n (n.kind + n.id)}
				{@const Icon = icons[n.kind] ?? Bell}
				<li><a href={n.href}><Icon size={20} /><div><b>{kind(n.kind)} · {n.title}</b><small>{n.organization ?? '—'} · {formatDate(n.at, i18n.locale, true)}</small></div></a></li>
			{/each}
		</ul>
	{/if}
</Card>

<style lang="scss">
	ul { list-style: none; margin: 0; padding: 0; li + li { border-top: 1px solid var(--border); } }
	a { display: flex; gap: 0.9rem; align-items: center; padding: 0.95rem 1.2rem; color: var(--fg); text-decoration: none; div { display: grid; } small { color: var(--fg-muted); font-size: var(--fs-xs); } &:hover { background: var(--surface-2); } }
</style>
