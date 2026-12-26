<script lang="ts">
	import { Inbox, CheckCircle2, XCircle, Clock } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Badge, Card, PageHeader, StatCard, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const v = $derived(data.v);
	const when = (d?: string | null) => (d ? formatDate(d, i18n.locale, true) : '—');
	const statusLabel = (s: string) => (s === 'verified' ? L('Approuvée', 'Approved') : s === 'rejected' ? L('Refusée', 'Rejected') : L('À traiter', 'To process'));
	const live = (s: string) =>
		({ sandbox: L('Pas de demande', 'No request'), identity_pending: L('En attente', 'Pending'), identity_approved: L('Identité validée', 'Identity approved'), identity_rejected: L('Refusée', 'Rejected'), live: 'Live' })[s] ?? s;
</script>

<svelte:head><title>{L('Vérifications', 'Verifications')} · Kafintech</title></svelte:head>
<PageHeader
	title={L('Vérifications d’identité', 'Identity verifications')}
	subtitle={L('Identité des organisations clientes qui demandent le passage en Live. Vous ne validez que ces dossiers ; les clients finaux sont validés par les organisations.', 'Identity of client organizations requesting Live access. You only validate these cases; end customers are validated by the organizations themselves.')}
/>

<div class="stack">
	<div class="stats">
		<StatCard label={L('Demandes reçues', 'Requests received')} value={v.counts.received} icon={Inbox} />
		<StatCard label={L('À traiter', 'To process')} value={v.counts.to_process} icon={Clock} tone="warning" />
		<StatCard label={L('Approuvées', 'Approved')} value={v.counts.approved} icon={CheckCircle2} tone="success" />
		<StatCard label={L('Refusées', 'Rejected')} value={v.counts.rejected} icon={XCircle} tone="danger" />
	</div>

	<Card title={L('À traiter', 'To process')} padded={false}>
		<Table caption={L('File de traitement', 'Queue')}>
			<thead><tr><th>{L('Demandeur', 'Requester')}</th><th>{L('Organisation', 'Organization')}</th><th>{L('Document', 'Document')}</th><th>{L('Pays', 'Country')}</th><th>{L('Reçue le', 'Received')}</th><th></th></tr></thead>
			<tbody>
				{#each v.queue as r (r.id)}
					<tr>
						<td><div class="req"><b>{r.requester_name ?? '—'}</b><small>{r.requester_email ?? ''}</small></div></td>
						<td><a class="cell-link" href="/app/admin/tenants/{r.organization_id}">{r.organization}</a></td>
						<td>{r.document_type}</td><td>{r.country_code}</td><td>{when(r.created_at)}</td>
						<td><a class="cell-link" href="/app/admin/verifications/{r.id}">{L('Examiner', 'Review')} →</a></td>
					</tr>
				{:else}
					<tr><td colspan="6" class="muted">{L('Aucune demande en attente.', 'No pending request.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>

	<Card title={L('Historique des décisions', 'Decision history')} padded={false}>
		<Table caption={L('Historique', 'History')}>
			<thead><tr><th>{L('Demandeur', 'Requester')}</th><th>{L('Organisation', 'Organization')}</th><th>{L('Décision', 'Decision')}</th><th>{L('Traitée par', 'Processed by')}</th><th>{L('Le', 'On')}</th><th>{L('Motif', 'Reason')}</th><th></th></tr></thead>
			<tbody>
				{#each v.history as r (r.id)}
					<tr>
						<td><div class="req"><b>{r.requester_name ?? '—'}</b><small>{r.requester_email ?? ''}</small></div></td>
						<td>{r.organization}</td>
						<td><Badge tone={r.status === 'verified' ? 'success' : 'danger'} dot>{statusLabel(r.status)}</Badge></td>
						<td>{r.decided_by ?? '—'}</td><td>{when(r.decided_at)}</td><td>{r.decision_reason ?? '—'}</td>
						<td><a class="cell-link" href="/app/admin/verifications/{r.id}">{L('Voir', 'View')}</a></td>
					</tr>
				{:else}
					<tr><td colspan="7" class="muted">{L('Aucune décision pour le moment.', 'No decision yet.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>

	<Card title={L('Organisations : identité validée ou non', 'Organizations: identity validated or not')} padded={false}>
		<Table caption={L('Organisations', 'Organizations')}>
			<thead><tr><th>{L('Organisation', 'Organization')}</th><th>{L('Identité', 'Identity')}</th><th>{L('Statut', 'Status')}</th></tr></thead>
			<tbody>
				{#each v.tenants as t (t.organization_id)}
					<tr>
						<td><a class="cell-link" href="/app/admin/tenants/{t.organization_id}">{t.organization}</a></td>
						<td><Badge tone={t.identity_validated ? 'success' : 'neutral'} dot>{t.identity_validated ? L('Validée', 'Validated') : L('Non validée', 'Not validated')}</Badge></td>
						<td>{live(t.live_status)}</td>
					</tr>
				{/each}
			</tbody>
		</Table>
	</Card>
</div>

<style lang="scss">
	.req { display: grid; line-height: 1.25; small { color: var(--fg-muted); } }
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 0.9rem; }
</style>
