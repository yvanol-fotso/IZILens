<script lang="ts">
	import { Building2, FileCheck2, Building, ScanFace, Users, Inbox } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { AuditTable } from '$lib/components/audit';
	import { Card, PageHeader, StatCard } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const s = $derived(data.summary);
	const queues = $derived([
		{ k: 'kyc', label: L('KYC à traiter', 'KYC to review'), n: s.pending.kyc, href: '/app/admin/kyc?status=manual_review', icon: FileCheck2 },
		{ k: 'kyb', label: L('KYB à traiter', 'KYB to review'), n: s.pending.kyb, href: '/app/admin/kyb?status=manual_review', icon: Building },
		{ k: 'liveness', label: L('Liveness à revoir', 'Liveness to review'), n: s.pending.liveness, href: '/app/admin/liveness?status=review', icon: ScanFace }
	]);
</script>

<svelte:head><title>{L('Synthèse', 'Summary')} · Kafintech</title></svelte:head>
<PageHeader title={L('Synthèse de la plateforme', 'Platform summary')} subtitle={L('Vue d’ensemble des organisations, des demandes en cours et de l’activité.', 'Overview of organizations, pending requests and activity.')} />

<div class="stack">
	<section class="queues" aria-label={L('Demandes en attente', 'Pending requests')}>
		{#each queues as q (q.k)}
			{@const Icon = q.icon}
			<a class="q" class:hot={q.n > 0} href={q.href}><Icon size={22} /><span>{q.label}</span><b>{q.n}</b></a>
		{/each}
	</section>

	<div class="stats">
		<StatCard label={L('Organisations', 'Organizations')} value={s.organizations.total} hint={`${s.organizations.active} ${L('actives', 'active')}`} icon={Building2} />
		<StatCard label={L('Utilisateurs clients', 'Client users')} value={s.members} hint={`${s.staff} ${L('membres Kafintech', 'Kafintech members')}`} icon={Users} tone="info" />
		<StatCard label={L('Dossiers KYC', 'KYC files')} value={s.kyc.total} icon={FileCheck2} tone="success" />
		<StatCard label={L('Dossiers KYB', 'KYB files')} value={s.kyb.total} icon={Building} tone="warning" />
		<StatCard label={L('Sessions liveness', 'Liveness sessions')} value={s.liveness.total} hint={`${s.liveness.passed} ${L('réussies', 'passed')}`} icon={ScanFace} tone="info" />
	</div>

	<div class="two">
		<Card title={L('Organisations les plus actives', 'Most active organizations')}>
			{#if s.top_organizations.length}
				<ol class="top">{#each s.top_organizations as o (o.id)}<li><a href="/app/admin/tenants/{o.id}">{o.name}</a><b>{o.cases} {L('dossiers', 'files')}</b></li>{/each}</ol>
			{:else}<p class="muted"><Inbox size={16} /> {L('Aucune activité pour le moment.', 'No activity yet.')}</p>{/if}
		</Card>
		<Card title={L('Dossiers KYC par statut', 'KYC files by status')}>
			<ul class="by">{#each Object.entries(s.kyc.by_status) as [k, n] (k)}<li><span>{i18n.t(`status.${k}`)}</span><b>{n}</b></li>{:else}<li class="muted">—</li>{/each}</ul>
		</Card>
	</div>

	<Card title={L('Activité récente', 'Recent activity')} padded={false}><AuditTable logs={s.recent} /></Card>
</div>

<style lang="scss">
	.queues { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.9rem; }
	.q { display: flex; align-items: center; gap: 0.8rem; padding: 1.1rem 1.25rem; border-radius: var(--radius-lg); border: 1px solid var(--border); background: var(--surface); color: var(--fg); text-decoration: none; span { flex: 1; font-weight: 700; } b { font-size: 1.6rem; }
		&.hot { border-color: var(--warning); background: var(--warning-bg); } &:hover { border-color: var(--primary); } }
	.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.9rem; }
	.two { display: grid; grid-template-columns: 1fr 1fr; gap: 1.25rem; @media (max-width: 900px) { grid-template-columns: 1fr; } }
	.top, .by { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.5rem; li { display: flex; justify-content: space-between; gap: 1rem; font-size: var(--fs-sm); padding-bottom: 0.45rem; border-bottom: 1px solid var(--border); } }
</style>
