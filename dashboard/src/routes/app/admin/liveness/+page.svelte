<script lang="ts">
	import { ScanFace } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate, formatPercent } from '$lib/utils/format';
	import { AdminFilter } from '$lib/components/admin';
	import { Badge, Card, EmptyState, PageHeader, Pagination, StatCard, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const names: Record<string, [string, string]> = { pending: ['En attente', 'Pending'], passed: ['Réussi', 'Passed'], review: ['À revoir', 'To review'], failed: ['Échec', 'Failed'], expired: ['Expiré', 'Expired'], cancelled: ['Annulé', 'Cancelled'] };
	const tone = (s: string) => (s === 'passed' ? 'success' : s === 'failed' ? 'danger' : s === 'review' ? 'warning' : s === 'pending' ? 'info' : 'neutral') as 'success' | 'danger' | 'warning' | 'info' | 'neutral';
	const lab = (s: string) => (names[s] ? names[s][en ? 1 : 0] : s);
	const statuses = $derived(Object.keys(names).map((v) => ({ value: v, label: lab(v) })));
	const orgName = (id: string) => data.orgs.find((o: any) => o.id === id)?.name ?? '—';
</script>

<svelte:head><title>Liveness · Kafintech</title></svelte:head>
<PageHeader title={L('Liveness & détection faciale', 'Liveness & face detection')} subtitle={L('Sessions des organisations : ouvrez le dossier pour comparer le visage au document et trancher.', 'Organization sessions: open the file to compare the face with the document and decide.')} />
<div class="stack">
	{#if data.stats}
		<div class="stats">
			<StatCard label={L('Sessions', 'Sessions')} value={data.stats.total} icon={ScanFace} />
			<StatCard label={L('À revoir', 'To review')} value={data.stats.review} tone="warning" />
			<StatCard label={L('Réussies', 'Passed')} value={data.stats.passed} tone="success" />
			<StatCard label={L('Échecs', 'Failed')} value={data.stats.failed} tone="danger" />
		</div>
	{/if}
	{#if data.error}<p class="err" role="alert">{data.error}</p>{/if}
	<Card padded={false}>
		<AdminFilter {statuses} orgs={data.orgs} placeholder={L('Référence du dossier', 'Case reference')} />
		{#if data.list.items.length === 0}
			<EmptyState icon={ScanFace} title={L('Aucune session', 'No session')} description={L('Aucune session ne correspond à ces filtres.', 'No session matches these filters.')} />
		{:else}
			<Table caption="Liveness">
				<thead><tr><th>{L('Dossier', 'Case')}</th><th>{L('Organisation', 'Organization')}</th><th>{L('Méthode', 'Method')}</th><th>{L('Statut', 'Status')}</th><th class="num">{L('Similarité', 'Similarity')}</th><th>{L('Date', 'Date')}</th></tr></thead>
				<tbody>
					{#each data.list.items as s (s.id)}
						<tr>
							<td><a class="cell-link" href="/app/admin/kyc/{s.case_id}">{s.case_reference || s.case_id.slice(0, 8)}</a></td>
							<td>{s.organization ?? orgName(s.organization_id)}</td>
							<td>{s.source === 'video' ? L('Vidéo', 'Video') : L('Lien / QR', 'Link / QR')}</td>
							<td><Badge tone={tone(s.status)} dot>{lab(s.status)}</Badge></td>
							<td class="num">{s.match_score != null ? formatPercent(s.match_score, i18n.locale) : '—'}</td>
							<td>{formatDate(s.created_at, i18n.locale, true)}</td>
						</tr>
					{/each}
				</tbody>
			</Table>
			<Pagination page={data.page} pageSize={20} total={data.list.total} />
		{/if}
	</Card>
</div>

<style lang="scss">
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.9rem; }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; }
</style>
