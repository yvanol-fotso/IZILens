<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { AuditTable } from '$lib/components/audit';
	import { Card, PageHeader, Pagination } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
</script>

<svelte:head><title>{L('Journal d’audit', 'Audit log')} · Kafintech</title></svelte:head>
<PageHeader title={L('Journal d’audit', 'Audit log')} subtitle={L('Toutes les actions sensibles de la plateforme, toutes organisations confondues.', 'All sensitive platform actions across organizations.')} />
<Card padded={false}>
	<form method="GET" class="f"><input name="action" value={data.action} placeholder={L('Filtrer par action (ex. kyc.document.viewed)', 'Filter by action (e.g. kyc.document.viewed)')} /><button>{L('Filtrer', 'Filter')}</button></form>
	<AuditTable logs={data.logs.items} />
	<Pagination page={data.page} pageSize={50} total={data.logs.total} />
</Card>

<style lang="scss">
	.f { display: flex; gap: 0.6rem; padding: 1rem 1.2rem; border-bottom: 1px solid var(--border); input { flex: 1; height: 40px; padding: 0 0.8rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; } button { height: 40px; padding: 0 1rem; border: 0; border-radius: var(--radius-sm); background: var(--primary); color: var(--primary-fg); font-weight: 700; } }
</style>
