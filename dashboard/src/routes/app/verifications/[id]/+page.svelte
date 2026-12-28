<script lang="ts">
	import { ArrowLeft, LoaderCircle } from '@lucide/svelte';
	import { invalidateAll } from '$app/navigation';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { can } from '$lib/config/permissions';
	import { moduleEnabled } from '$lib/config/modules';
	import { CaseSummary, DocumentViewer } from '$lib/components/verifications';
	import { faceToast } from '$lib/components/liveness/faceToast';
	import { ExtractionPanel, LivenessPanel, kycText } from '$lib/components/kyc';
	import { LivenessLauncher } from '$lib/components/liveness';
	import { page } from '$app/state';
	import { Button, PageHeader } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const tx = $derived(kycText(i18n.locale));
	const kyc = $derived(data.kyc as typeof data.kyc & Record<string, any>);
	const processing = $derived(kyc.status === 'processing' || kyc.status === 'created');
	const livenessPending = $derived(kyc.liveness?.status === 'pending');
	const livenessAllowed = $derived(moduleEnabled(data.user, 'liveness'));
	const canStartLiveness = $derived(livenessAllowed && can(data.user.role, 'cases:create') && (kyc.allowed_actions ?? []).includes('start_liveness'));
	const showLiveness = $derived(livenessAllowed && (kyc.biometrics_required || kyc.liveness || canStartLiveness));

	const showLauncher = $derived(canStartLiveness && kyc.liveness?.status !== 'passed');
	const lForm = $derived((form as any)?.mode ? (form as any) : null);

	let progress = $state(5);
	$effect(() => {
		if (!processing) return;
		const bar = setInterval(() => (progress += (95 - progress) * 0.04), 1000);
		return () => clearInterval(bar);
	});

	let previous: string | null = null;
	$effect(() => {
		const status = kyc.liveness?.status ?? 'none';
		if (previous && previous !== status && ['passed', 'review', 'failed'].includes(status)) faceToast(status, i18n.locale, page.url.pathname);
		previous = status;
	});

	$effect(() => {
		if (!processing && !livenessPending) return;
		const url = `/api/v1/kyc/cases/${kyc.id}`;
		const timer = setInterval(async () => {
			const res = await fetch(url).catch(() => null);
			if (res?.ok || res?.status === 401) await invalidateAll();
		}, processing ? 2500 : 4000);
		return () => clearInterval(timer);
	});
</script>

<PageHeader title={kyc.ref || 'REF-' + kyc.id.slice(0, 6).toUpperCase()} subtitle={kyc.reference ?? ''}>
	{#snippet actions()}<Button href="/app/verifications" variant="ghost">{#snippet icon()}<ArrowLeft size={18} />{/snippet}{t('common.back')}</Button>{/snippet}
</PageHeader>

<div class="layout">
	<div class="main stack">
		<CaseSummary {kyc} />
		{#if processing}
			<div class="busy"><LoaderCircle size={20} class="spin" /><div><b>{tx.processing}</b><small>{tx.processingHint}</small><progress max="100" value={progress} style="width: 100%"></progress></div></div>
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
		{#if showLauncher}<LivenessLauncher fixedCase={kyc.id} initialMode={page.url.searchParams.get('liveness') ?? 'link'} returnTo={page.url.searchParams.has('liveness') ? '/app/verifications/new' : ''} form={lForm} />{/if}
		{#if (kyc.allowed_actions ?? []).includes('view_documents')}<DocumentViewer caseId={kyc.id} documents={kyc.documents} />{/if}
	</div>
</div>

<style lang="scss">
	.layout { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1.25rem; }
	.busy { display: flex; gap: 0.8rem; align-items: center; padding: 1rem 1.2rem; border-radius: var(--radius); background: var(--info-bg); color: var(--info);
		div { display: grid; } small { color: var(--fg-muted); }
		:global(.spin) { animation: spin 1s linear infinite; flex-shrink: 0; }
	}
	@keyframes spin { to { transform: rotate(360deg); } }
</style>
