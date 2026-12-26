<script lang="ts">
	import { Building2 } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Badge, EmptyState, Table } from '$lib/components/shared';

	let { tenants }: { tenants: Record<string, any>[] } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const validated = (s: string) => s === 'live' || s === 'identity_approved';
</script>

{#if tenants.length === 0}
	<EmptyState icon={Building2} title={t('common.noData')} />
{:else}
	<Table caption={t('admin.tenants.title')}>
		<thead><tr><th>{L('Organisation', 'Organization')}</th><th>{L('Propriétaire', 'Owner')}</th><th>{L('Forfait', 'Plan')}</th><th>{L('Identité', 'Identity')}</th><th>{L('Statut', 'Status')}</th><th>{L('Créée le', 'Created')}</th></tr></thead>
		<tbody>
			{#each tenants as o (o.id)}
				<tr>
					<td><a class="cell-link" href="/app/admin/tenants/{o.id}">{o.name}</a></td>
					<td><div class="owner"><b>{o.owner_name ?? '—'}</b><small>{o.owner_email ?? ''}</small></div></td>
					<td>{o.plan ?? '—'}</td>
					<td><Badge tone={validated(o.live_status) ? 'success' : 'neutral'} dot>{validated(o.live_status) ? L('Validée', 'Validated') : L('Non validée', 'Not validated')}</Badge></td>
					<td><Badge tone={o.is_active ? 'success' : 'danger'} dot>{o.is_active ? t('common.active') : L('Suspendue', 'Suspended')}</Badge></td>
					<td>{o.created_at ? formatDate(o.created_at, i18n.locale) : '—'}</td>
				</tr>
			{/each}
		</tbody>
	</Table>
{/if}

<style lang="scss">
	.owner { display: grid; line-height: 1.25; small { color: var(--fg-muted); } }
</style>
