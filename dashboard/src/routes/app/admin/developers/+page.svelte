<script lang="ts">
	import { KeyRound, Webhook, Building2 } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Badge, Card, PageHeader, StatCard, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const t = $derived(data.usage.totals);
</script>

<svelte:head><title>{L('Développeurs', 'Developers')} · Kafintech</title></svelte:head>
<PageHeader title={L('Développeurs', 'Developers')} subtitle={L('Utilisation de l’API par les organisations : clés actives, webhooks et dernière utilisation.', 'API usage by organizations: active keys, webhooks and last use.')} />
<div class="stack">
	<div class="stats">
		<StatCard label={L('Organisations avec clés', 'Organizations with keys')} value={t.organizations_with_keys} icon={Building2} />
		<StatCard label={L('Clés actives', 'Active keys')} value={t.keys_active} icon={KeyRound} tone="success" />
		<StatCard label={L('Webhooks actifs', 'Active webhooks')} value={t.webhooks} icon={Webhook} tone="info" />
		<StatCard label={L('Demandes d’accès', 'Access requests')} value={data.requests.length} tone="warning" hint={L('en attente', 'pending')} />
	</div>
	<Card padded={false} title={L('Par organisation', 'By organization')}>
		<Table caption={L('Utilisation API', 'API usage')}>
			<thead><tr><th>{L('Organisation', 'Organization')}</th><th>{L('Production', 'Production')}</th><th class="num">{L('Clés actives', 'Active keys')}</th><th class="num">{L('Clés révoquées', 'Revoked keys')}</th><th class="num">Webhooks</th><th>{L('Dernière utilisation', 'Last used')}</th></tr></thead>
			<tbody>
				{#each data.usage.items as r (r.organization_id)}
					<tr>
						<td><a class="cell-link" href="/app/admin/tenants/{r.organization_id}">{r.organization}</a></td>
						<td><Badge tone={r.production_enabled ? 'success' : 'neutral'} dot>{r.production_enabled ? L('Activée', 'Enabled') : L('Sandbox', 'Sandbox')}</Badge></td>
						<td class="num">{r.keys_active}</td><td class="num">{r.keys_revoked}</td><td class="num">{r.webhooks}</td>
						<td>{r.last_used_at ? formatDate(r.last_used_at, i18n.locale, true) : '—'}</td>
					</tr>
				{:else}
					<tr><td colspan="6" class="muted">{L('Aucune organisation.', 'No organization.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>
</div>

<style lang="scss">
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.9rem; }
</style>
