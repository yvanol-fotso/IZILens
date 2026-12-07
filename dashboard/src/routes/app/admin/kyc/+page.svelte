<script lang="ts">
	import { FileSearch } from '@lucide/svelte';
	import { page } from '$app/state';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate, formatPercent } from '$lib/utils/format';
	import { AdminFilter } from '$lib/components/admin';
	import { Card, EmptyState, PageHeader, Pagination, RiskBadge, StatusBadge, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const en = $derived(i18n.locale === 'en');
	const orgName = (id: string) => data.orgs.find((o: any) => o.id === id)?.name ?? '—';
	const statuses = $derived(['manual_review', 'action_required', 'processing', 'verified', 'not_verified', 'failed', 'expired', 'in_progress', 'created'].map((s) => ({ value: s, label: t(`status.${s}`) })));
	const current = $derived(page.url.searchParams.get('status') ?? '');
</script>

<svelte:head><title>KYC · Kafintech</title></svelte:head>

<PageHeader
	title={en ? 'KYC · Identity verifications' : 'KYC · Vérifications d’identité'}
	subtitle={en ? 'Requests submitted by organizations. Compare the document and photo, then validate or reject.' : 'Demandes déposées par les organisations. Comparez le document et la photo, puis validez ou refusez.'}
/>
<div class="tabs">
	<a class:on={current === 'manual_review'} href="?status=manual_review">{en ? 'To review' : 'À traiter'}</a>
	<a class:on={current === 'action_required'} href="?status=action_required">{en ? 'Awaiting client' : 'En attente du client'}</a>
	<a class:on={current === ''} href="?">{en ? 'All' : 'Tous'}</a>
</div>
{#if data.error}<p class="err" role="alert">{data.error}</p>{/if}
<Card padded={false}>
	<AdminFilter {statuses} orgs={data.orgs} placeholder={en ? 'Reference' : 'Référence'} />
	{#if data.cases.items.length === 0}
		<EmptyState icon={FileSearch} title={en ? 'No verification' : 'Aucune vérification'} description={en ? 'Nothing matches these filters.' : 'Aucun dossier ne correspond à ces filtres.'} />
	{:else}
		<Table caption="KYC">
			<thead><tr><th>{t('verifications.columns.reference')}</th><th>{en ? 'Organization' : 'Organisation'}</th><th>{t('verifications.columns.type')}</th><th>{t('verifications.columns.status')}</th><th>{t('verifications.columns.risk')}</th><th class="num">{t('verifications.columns.confidence')}</th><th>{t('verifications.columns.date')}</th></tr></thead>
			<tbody>
				{#each data.cases.items as c (c.id)}
					<tr>
						<td><a class="cell-link" href="/app/admin/kyc/{c.id}">{c.reference || c.id.slice(0, 8)}</a>{#if c.is_onboarding} <span class="golive">{en ? 'Go-live · client identity' : 'Go-live · identité du client'}</span>{/if}</td>
						<td>{orgName(c.organization_id)}</td>
						<td>{c.document_type}</td>
						<td><StatusBadge status={c.status} staff /></td>
						<td><RiskBadge level={c.risk_level} /></td>
						<td class="num">{formatPercent(c.ocr_confidence, i18n.locale)}</td>
						<td>{formatDate(c.created_at, i18n.locale, true)}</td>
					</tr>
				{/each}
			</tbody>
		</Table>
		<Pagination page={data.page} pageSize={data.pageSize} total={data.cases.total} />
	{/if}
</Card>

<style lang="scss">
	.golive { font-size: var(--fs-xs); font-weight: 700; color: var(--primary); background: var(--primary-soft); padding: 0.1rem 0.5rem; border-radius: var(--radius-pill); white-space: nowrap; }
	.tabs { display: flex; gap: 0.4rem; margin-bottom: 1rem; flex-wrap: wrap; a { padding: 0.45rem 0.9rem; border-radius: var(--radius-pill); border: 1px solid var(--border-strong); font-size: var(--fs-sm); font-weight: 700; color: var(--fg-muted); text-decoration: none; &.on { background: var(--primary); border-color: var(--primary); color: var(--primary-fg); } } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; margin-bottom: 1rem; }
</style>
