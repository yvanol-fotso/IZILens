<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { Badge, Card, PageHeader, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const mods: Record<string, string> = { kyc: 'KYC', kyb: 'KYB', liveness: 'Liveness', api: 'API', biometrics: 'Biom.', aml: 'AML' };
	const st = (s: string) => ({ active: L('Actif', 'Active'), none: L('Aucun abonnement', 'No subscription'), ended: L('Terminé', 'Ended') })[s] ?? s;
</script>

<svelte:head><title>{L('Abonnements', 'Subscriptions')} · Kafintech</title></svelte:head>
<PageHeader title={L('Abonnements', 'Subscriptions')} subtitle={L('Vue d’ensemble des souscriptions : formule, modules activés et volume traité par organisation.', 'Overview of subscriptions: plan, enabled modules and volume per organization.')} />
<Card padded={false}>
	<Table caption={L('Abonnements', 'Subscriptions')}>
		<thead><tr><th>{L('Organisation', 'Organization')}</th><th>{L('Formule', 'Plan')}</th><th>{L('Statut', 'Status')}</th><th>{L('Modules', 'Modules')}</th><th class="num">KYC</th><th class="num">KYB</th><th>{L('Depuis', 'Since')}</th></tr></thead>
		<tbody>
			{#each data.data.items as r (r.organization_id)}
				<tr>
					<td><a class="cell-link" href="/app/admin/tenants/{r.organization_id}">{r.organization}</a>{#if !r.is_active} <Badge tone="neutral">{L('Suspendue', 'Suspended')}</Badge>{/if}</td>
					<td>{r.plan ?? '—'}</td>
					<td><Badge tone={r.status === 'active' ? 'success' : 'neutral'} dot>{st(r.status)}</Badge></td>
					<td><span class="mods">{#each r.modules as m (m)}<Badge tone="info">{mods[m] ?? m}</Badge>{/each}</span></td>
					<td class="num">{r.kyc_cases}</td>
					<td class="num">{r.kyb_cases}</td>
					<td>{r.started_at ?? '—'}</td>
				</tr>
			{:else}
				<tr><td colspan="7" class="muted">{L('Aucune organisation.', 'No organization.')}</td></tr>
			{/each}
		</tbody>
	</Table>
</Card>

<style lang="scss">
	.mods { display: flex; gap: 0.25rem; flex-wrap: wrap; }
</style>
