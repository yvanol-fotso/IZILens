<script lang="ts">
	import { ArrowLeft, LoaderCircle } from '@lucide/svelte';
	import { invalidateAll } from '$app/navigation';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { can } from '$lib/config/permissions';
	import { moduleEnabled } from '$lib/config/modules';
	import { CaseSummary, DecisionPanel, DocumentViewer, ReviewStatusNote } from '$lib/components/verifications';
	import { ExtractionPanel, LivenessPanel, kycText } from '$lib/components/kyc';
	import { LivenessLauncher } from '$lib/components/liveness';
	import { page } from '$app/state';
	import { Button, PageHeader } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const tx = $derived(kycText(i18n.locale));
	// Champs ajoutés par le backend (photo, liveness) : typés localement pour ne pas dépendre de $lib/types.
	const kyc = $derived(data.kyc as typeof data.kyc & Record<string, any>);
	const processing = $derived(kyc.status === 'processing' || kyc.status === 'created');
	const livenessPending = $derived(kyc.liveness?.status === 'pending');
	const livenessAllowed = $derived(moduleEnabled(data.user, 'liveness'));
	const canStartLiveness = $derived(livenessAllowed && can(data.user.role, 'cases:create') && (kyc.allowed_actions ?? []).includes('start_liveness'));
	const showLiveness = $derived(livenessAllowed && (kyc.biometrics_required || kyc.liveness || canStartLiveness));

	const decidable = $derived(can(data.user.role, 'cases:decide') && (kyc.allowed_actions ?? []).includes('decide'));
	const showLauncher = $derived(canStartLiveness && kyc.liveness?.status !== 'passed');
	const lForm = $derived((form as any)?.mode ? (form as any) : null);

	// Rafraîchissement automatique pendant l'analyse du document et l'attente du liveness.
	$effect(() => {
		if (!processing && !livenessPending) return;
		const timer = setInterval(() => invalidateAll(), processing ? 2500 : 4000);
		return () => clearInterval(timer);
	});
</script>

<PageHeader title={kyc.reference || kyc.id.slice(0, 8)} subtitle={kyc.id}>
	{#snippet actions()}<Button href="/app/verifications" variant="ghost">{#snippet icon()}<ArrowLeft size={18} />{/snippet}{t('common.back')}</Button>{/snippet}
</PageHeader>

<div class="layout">
	<div class="main stack">
		<CaseSummary {kyc} />
		{#if processing}
			<div class="busy"><LoaderCircle size={20} class="spin" /><div><b>{tx.processing}</b><small>{tx.processingHint}</small></div></div>
		{/if}
		<ExtractionPanel {kyc} result={data.result} />
		{#if showLiveness}
			<LivenessPanel
				session={kyc.liveness}
				link={(form as any)?.liveness}
				error={(form as any)?.livenessError}
				canStart={canStartLiveness}
				required={!!kyc.biometrics_required}
				portraitImage={kyc.portrait?.image}
				caseId={kyc.id}
			/>
		{/if}
		{#if showLauncher}<LivenessLauncher fixedCase={kyc.id} initialMode={page.url.searchParams.get('liveness') ?? 'link'} form={lForm} />{/if}
		<DocumentViewer caseId={kyc.id} documents={kyc.documents} />
	</div>
	<aside>
		{#if decidable}
			<DecisionPanel {form} canDecide={true} pending={true} canLiveness={false} />
		{:else}
			<ReviewStatusNote status={kyc.status} reason={kyc.decision_reason ?? kyc.status_reason} decidedBy={kyc.decided_by_name} decidedAt={kyc.decided_at} platform={!!kyc.is_onboarding} />
		{/if}
	</aside>
</div>

<style lang="scss">
	.layout { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 1.25rem; align-items: start; }
	aside { position: sticky; top: 84px; }
	.busy { display: flex; gap: 0.8rem; align-items: center; padding: 1rem 1.2rem; border-radius: var(--radius); background: var(--info-bg); color: var(--info);
		div { display: grid; } small { color: var(--fg-muted); }
		:global(.spin) { animation: spin 1s linear infinite; flex-shrink: 0; }
	}
	@keyframes spin { to { transform: rotate(360deg); } }
	@media (max-width: 1000px) { .layout { grid-template-columns: 1fr; } aside { position: static; } }
</style>
