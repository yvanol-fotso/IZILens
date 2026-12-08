<script lang="ts">
	import { KeyRound, Webhook, Rocket } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Badge, Card, PageHeader, StatCard, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const t = $derived(data.usage.totals);
</script>

<svelte:head><title>{L('Développeurs', 'Developers')} · Kafintech</title></svelte:head>
<PageHeader title={L('Développeurs', 'Developers')} subtitle={L('Intégrations API des organisations : clé sandbox, clé Live, webhooks et dernière utilisation.', 'Organization API integrations: sandbox key, Live key, webhooks and last use.')} />
<div class="stack">
	<div class="stats">
		<StatCard label={L('Clés sandbox', 'Sandbox keys')} value={t.sandbox_keys} icon={KeyRound} />
		<StatCard label={L('Clés Live', 'Live keys')} value={t.live_keys} icon={Rocket} tone="success" />
		<StatCard label={L('Webhooks actifs', 'Active webhooks')} value={t.webhooks} icon={Webhook} tone="info" />
	</div>
	<Card padded={false} title={L('Par organisation', 'By organization')}>
		<Table caption={L('Intégrations', 'Integrations')}>
			<thead><tr><th>{L('Organisation', 'Organization')}</th><th>Sandbox</th><th>Live</th><th class="num">Webhooks</th><th class="num">{L('Dossiers API', 'API cases')}</th><th class="num">{L('Crédits', 'Credits')}</th><th>{L('Dernière utilisation', 'Last used')}</th></tr></thead>
			<tbody>
				{#each data.usage.items as r (r.organization_id)}
					<tr>
						<td><a class="cell-link" href="/app/admin/tenants/{r.organization_id}">{r.organization}</a></td>
						<td><Badge tone={r.sandbox_key ? 'success' : 'neutral'} dot>{r.sandbox_key ? L('Active', 'Active') : '—'}</Badge></td>
						<td><Badge tone={r.live_key ? 'success' : 'neutral'} dot>{r.live_key ? L('Active', 'Active') : r.live_status === 'live' ? L('À générer', 'To generate') : '—'}</Badge></td>
						<td class="num">{r.webhooks}</td><td class="num">{r.cases}</td><td class="num">{r.credits_balance}</td>
						<td>{r.last_used_at ? formatDate(r.last_used_at, i18n.locale, true) : '—'}</td>
					</tr>
				{:else}
					<tr><td colspan="7" class="muted">{L('Aucune organisation.', 'No organization.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>
</div>

<style lang="scss">
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.9rem; }
</style>
