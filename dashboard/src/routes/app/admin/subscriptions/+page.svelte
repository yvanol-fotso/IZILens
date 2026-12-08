<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Badge, Card, PageHeader, StatCard, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const d = $derived(data.data);
	const live = (s: string) => ({ sandbox: 'Sandbox', identity_pending: L('Identité en cours', 'Identity pending'), identity_approved: L('Identité validée', 'Identity approved'), identity_rejected: L('Identité refusée', 'Identity rejected'), live: 'Live' })[s] ?? s;
</script>

<svelte:head><title>{L('Abonnements', 'Subscriptions')} · Kafintech</title></svelte:head>
<PageHeader title={L('Abonnements', 'Subscriptions')} subtitle={L('Vue 360° : forfait, parcours vers le Live, crédits, factures et volume traité par organisation.', '360° view: plan, Live journey, credits, invoices and volume per organization.')} />
<div class="stack">
	<div class="stats">
		<StatCard label={L('Organisations', 'Organizations')} value={d.total} />
		<StatCard label={L('Abonnées', 'Subscribed')} value={d.subscribed} tone="success" />
		{#each Object.entries(d.by_plan) as [plan, n] (plan)}<StatCard label={plan} value={n} tone="info" />{/each}
	</div>
	<Card padded={false}>
		<Table caption={L('Abonnements', 'Subscriptions')}>
			<thead><tr><th>{L('Organisation', 'Organization')}</th><th>{L('Forfait', 'Plan')}</th><th>{L('Parcours', 'Journey')}</th><th>{L('Depuis', 'Since')}</th><th class="num">{L('Crédits', 'Credits')}</th><th class="num">{L('Factures', 'Invoices')}</th><th class="num">KYC</th><th class="num">KYB</th></tr></thead>
			<tbody>
				{#each d.items as r (r.organization_id)}
					<tr>
						<td><a class="cell-link" href="/app/admin/tenants/{r.organization_id}">{r.organization}</a>{#if !r.is_active} <Badge tone="neutral">{L('Suspendue', 'Suspended')}</Badge>{/if}</td>
						<td>{#if r.plan}<Badge tone="success" dot>{r.plan}</Badge>{:else}<span class="muted">{L('Aucun', 'None')}</span>{/if}</td>
						<td>{live(r.live_status)}</td>
						<td>{r.started_at ? formatDate(r.started_at, i18n.locale) : '—'}</td>
						<td class="num">{r.credits_balance}</td><td class="num">{r.invoices_paid}</td>
						<td class="num">{r.kyc_cases}</td><td class="num">{r.kyb_cases}</td>
					</tr>
				{:else}
					<tr><td colspan="8" class="muted">{L('Aucune organisation.', 'No organization.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>
</div>

<style lang="scss">
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0.9rem; }
</style>
