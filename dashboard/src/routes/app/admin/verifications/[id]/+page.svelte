<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { invalidateAll } from '$app/navigation';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { KycDecisionPanel } from '$lib/components/admin';
	import { CaseSummary, DocumentViewer } from '$lib/components/verifications';
	import { ExtractionPanel, LivenessPanel } from '$lib/components/kyc';
	import { Button, Card, PageHeader } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const kyc = $derived(data.kyc as typeof data.kyc & Record<string, any>);
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const who = $derived(kyc.requester ?? { full_name: null, email: null, organization: data.organization });
	const processing = $derived(kyc.status === 'processing' || kyc.status === 'created');
	const pending = $derived(kyc.status === 'manual_review' && (kyc.allowed_actions ?? ['decide']).includes('decide'));

	$effect(() => {
		if (!processing) return;
		const timer = setInterval(() => invalidateAll(), 3000);
		return () => clearInterval(timer);
	});
</script>

<svelte:head><title>{who.full_name ?? who.organization ?? 'KYC'} · Kafintech</title></svelte:head>

<PageHeader title={who.full_name ?? who.organization ?? '—'} subtitle={[who.organization, who.email].filter(Boolean).join(' · ')}>
	{#snippet actions()}<Button href="/app/admin/verifications" variant="ghost">{#snippet icon()}<ArrowLeft size={18} />{/snippet}{t('common.back')}</Button>{/snippet}
</PageHeader>

<div class="layout">
	<div class="main stack">
		<Card title={L('Informations saisies par le client', 'Information entered by the client')}>
			<dl class="who">
				<div><dt>{L('Nom', 'Name')}</dt><dd>{who.full_name ?? '—'}</dd></div>
				<div><dt>{L('E-mail', 'Email')}</dt><dd>{who.email ?? '—'}</dd></div>
				<div><dt>{L('Organisation', 'Organization')}</dt><dd>{who.organization ?? '—'}</dd></div>
			</dl>
		</Card>
		<CaseSummary {kyc} staff />
		<ExtractionPanel {kyc} result={null} />
		{#if kyc.liveness || kyc.biometrics_required}
			<LivenessPanel session={kyc.liveness} link={null} error={null} canStart={false} required={!!kyc.biometrics_required} portraitImage={kyc.portrait?.image} />
		{/if}
		<DocumentViewer caseId={kyc.id} documents={kyc.documents} base="/api/v1/admin/kyc/cases" />
	</div>
	<aside><KycDecisionPanel {form} {pending} status={kyc.status} decidedReason={kyc.decision_reason ?? kyc.status_reason} /></aside>
</div>

<style lang="scss">
	.layout { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 1.25rem; align-items: start; }
	.who { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin: 0; dt { color: var(--fg-muted); font-size: var(--fs-xs); font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; } dd { margin: 0.2rem 0 0; font-weight: 700; } }
	aside { position: sticky; top: 84px; }
	@media (max-width: 1000px) { .layout { grid-template-columns: 1fr; } aside { position: static; } }
</style>
