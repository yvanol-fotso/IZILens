<script lang="ts">
	import { Building2, FileCheck2, Users, Coins, ShieldCheck } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { Card, PageHeader, StatCard } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const s = $derived(data.summary);
	const liveLabel = (k: string) =>
		({ sandbox: L('Sandbox', 'Sandbox'), identity_pending: L('Identité en cours', 'Identity pending'), identity_approved: L('Identité validée', 'Identity approved'), identity_rejected: L('Identité refusée', 'Identity rejected'), live: 'Live' })[k] ?? k;
</script>

<svelte:head><title>{L('Synthèse', 'Summary')} · Kafintech</title></svelte:head>
<PageHeader title={L('Synthèse de la plateforme', 'Platform summary')} subtitle={L('Organisations clientes, validations d’identité en cours et abonnements.', 'Client organizations, pending identity checks and subscriptions.')} />

<div class="stack">
	<a class="queue" class:hot={s.verifications.pending > 0} href="/app/admin/verifications">
		<ShieldCheck size={24} />
		<span>{L('Vérifications d’identité à traiter', 'Identity verifications to process')}</span>
		<b>{s.verifications.pending}</b>
	</a>

	<div class="stats">
		<StatCard label={L('Organisations', 'Organizations')} value={s.organizations.total} hint={`${s.organizations.active} ${L('actives', 'active')} · ${s.organizations.suspended} ${L('suspendues', 'suspended')}`} icon={Building2} />
		<StatCard label={L('Utilisateurs clients', 'Client users')} value={s.members} hint={`${s.staff} ${L('membres Kafintech', 'Kafintech members')}`} icon={Users} tone="info" />
		<StatCard label={L('Identités validées', 'Identities approved')} value={s.verifications.approved} hint={`${s.verifications.rejected} ${L('refusées', 'rejected')}`} icon={FileCheck2} tone="success" />
		<StatCard label={L('Crédits en circulation', 'Credits outstanding')} value={s.credits_outstanding} icon={Coins} tone="warning" />
	</div>

	<div class="two">
		<Card title={L('Parcours vers le Live', 'Journey to Live')}>
			<ul class="by">{#each Object.entries(s.live_status) as [k, n] (k)}<li><span>{liveLabel(k)}</span><b>{n}</b></li>{:else}<li class="muted">—</li>{/each}</ul>
		</Card>
		<Card title={L('Abonnements par forfait', 'Subscriptions by plan')}>
			<ul class="by">{#each Object.entries(s.plans) as [k, n] (k)}<li><span>{k}</span><b>{n}</b></li>{:else}<li class="muted">{L('Aucun abonnement.', 'No subscription yet.')}</li>{/each}</ul>
		</Card>
	</div>
</div>

<style lang="scss">
	.queue { display: flex; align-items: center; gap: 0.9rem; padding: 1.2rem 1.4rem; border-radius: var(--radius-lg); border: 1px solid var(--border); background: var(--surface); color: var(--fg); text-decoration: none; span { flex: 1; font-weight: 700; } b { font-size: 1.8rem; }
		&.hot { border-color: var(--warning); background: var(--warning-bg); } &:hover { border-color: var(--primary); } }
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.9rem; }
	.two { display: grid; grid-template-columns: 1fr 1fr; gap: 1.25rem; @media (max-width: 900px) { grid-template-columns: 1fr; } }
	.by { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.5rem; li { display: flex; justify-content: space-between; gap: 1rem; font-size: var(--fs-sm); padding-bottom: 0.45rem; border-bottom: 1px solid var(--border); } }
</style>
