<script lang="ts">
	import { enhance } from '$app/forms';
	import { BadgeCheck, CircleCheck, CircleDot, Clock, LoaderCircle, Rocket } from '@lucide/svelte';
	import { invalidateAll } from '$app/navigation';
	import { page } from '$app/state';
	import { faceToast } from '$lib/components/liveness/faceToast';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { LivenessLauncher } from '$lib/components/liveness';
	import { Badge, Card } from '$lib/components/shared';

	let { credits, documents, form }: { credits: Record<string, any>; documents: { value: string; label: string }[]; form?: Record<string, any> | null } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const st = $derived(credits.live_status as string);
	const onboarding = $derived(credits.onboarding as { case_id: string; status: string; decision_reason?: string; liveness_done?: boolean; needs_resubmit?: boolean } | null);
	let busy = $state(false);
	let doc = $state(documents[0]?.value ?? '');
	const hasBack = $derived(!doc.split(':')[1]?.startsWith('passport'));
	const resubmit = $derived(!!onboarding?.needs_resubmit);
	const step = $derived(st === 'sandbox' || st === 'identity_rejected' || resubmit ? 1 : st === 'identity_pending' ? 2 : 3);
	const submitted = $derived(step === 2 && !!onboarding?.liveness_done);
	const analyzing = $derived(step === 2 && (onboarding?.status === 'processing' || onboarding?.status === 'created'));

	// Tant qu'on attend (analyse, capture sur un téléphone, décision de Kafintech), la page se met à jour seule.
	$effect(() => {
		if (st !== 'identity_pending' || resubmit) return;
		const timer = setInterval(() => invalidateAll(), analyzing ? 2500 : 5000);
		return () => clearInterval(timer);
	});

	// Liveness terminé pendant que la page est ouverte (téléphone ou vidéo) : confirmation.
	let seen: boolean | null = null;
	$effect(() => {
		const done = !!onboarding?.liveness_done;
		if (seen === false && done) faceToast('passed', i18n.locale, page.url.pathname);
		seen = done;
	});
</script>

<Card title={L('Passer en production (Live)', 'Go live')} description={L('Validez l’identité de votre organisation, puis choisissez un forfait : votre clé Live est alors générée.', 'Verify your organization’s identity, then pick a plan: your Live key is then generated.')}>
	<ol class="steps">
		<li class:on={step === 1} class:done={step > 1}>{#if step > 1}<CircleCheck size={16} />{:else}<CircleDot size={16} />{/if}{L('1. Pièce d’identité', '1. ID document')}</li>
		<li class:on={step === 2 && !submitted} class:done={step > 2 || submitted}>{#if step > 2 || submitted}<CircleCheck size={16} />{:else}<CircleDot size={16} />{/if}{L('2. Liveness et validation Kafintech', '2. Liveness & Kafintech review')}</li>
		<li class:on={step === 3}><CircleDot size={16} />{L('3. Forfait et clé Live', '3. Plan & Live key')}</li>
	</ol>

	{#if form?.error}<p class="err" role="alert">{form.error}</p>{/if}

	{#if step === 1}
		{#if resubmit}<p class="err">{L('Votre pièce d’identité doit être déposée à nouveau (illisible ou complément demandé)', 'Please upload your ID document again (unreadable or more information requested)')}{onboarding?.decision_reason ? ` : ${onboarding.decision_reason}` : '.'}</p>{/if}
		{#if st === 'identity_rejected'}<p class="err">{L('Votre identité a été refusée par Kafintech', 'Kafintech rejected your identity')}{onboarding?.decision_reason ? ` : ${onboarding.decision_reason}` : ''}. {L('Déposez à nouveau vos documents ou contactez le support.', 'Please upload your documents again or contact support.')} <a href="/contact">{L('Contacter le support', 'Contact support')}</a></p>{/if}
		<form method="POST" action="?/identity" enctype="multipart/form-data" class="grid" use:enhance={() => { busy = true; return async ({ update }) => { await update({ reset: false }); busy = false; }; }}>
			<label>{L('Document', 'Document')}
				<select name="document" bind:value={doc} required>{#each documents as d (d.value)}<option value={d.value}>{d.label}</option>{/each}</select>
			</label>
			<label>{hasBack ? L('Recto', 'Front') : L('Page d’identité', 'Identity page')}<input type="file" name="front" accept="image/jpeg,image/png" required /></label>
			{#if hasBack}<label>{L('Verso', 'Back')}<input type="file" name="back" accept="image/jpeg,image/png" /></label>{/if}
			<button class="btn primary" type="submit" disabled={busy}>{busy ? L('Envoi…', 'Sending…') : L('Envoyer mon identité', 'Submit my identity')}</button>
		</form>
	{:else if step === 2}
		{#if submitted}
			<p class="banner wait" role="status"><Clock size={18} />{L('Votre pièce et votre liveness ont été transmis. En attente du traitement par l’administration Kafintech : l’étape 3 s’activera après validation.', 'Your document and liveness have been submitted. Waiting for the Kafintech administration: step 3 unlocks once approved.')}</p>
		{:else if analyzing}
			<p class="banner wait" role="status"><LoaderCircle size={18} class="spin" />{L('Lecture de votre pièce en cours…', 'Reading your document…')}</p>
		{:else}
			<p class="info"><Badge tone="info" dot>{L('Liveness requis', 'Liveness required')}</Badge> {L('Ajoutez votre liveness (lien/QR ou vidéo). L’équipe Kafintech examine ensuite votre dossier et valide votre identité.', 'Add your liveness (link/QR or video). The Kafintech team then reviews your file and validates your identity.')}</p>
			{#if onboarding}<LivenessLauncher fixedCase={onboarding.case_id} form={form?.mode ? form : null} />{/if}
		{/if}
	{:else if st === 'identity_approved'}
		<p class="banner ok" role="status"><BadgeCheck size={18} />{L('Vérification validée par Kafintech (pièce et liveness). Choisissez un forfait : votre clé Live est générée immédiatement.', 'Verification approved by Kafintech (document and liveness). Pick a plan: your Live key is generated immediately.')}</p>
		<a class="btn primary" href="/app/billing"><Rocket size={16} />{L('3. Choisir un forfait', '3. Choose a plan')}</a>
	{:else}
		<p class="ok"><BadgeCheck size={18} />{L('Vous êtes en production : votre clé Live est active.', 'You are live: your Live key is active.')}</p>
	{/if}
</Card>

<style lang="scss">
	.steps { list-style: none; display: flex; gap: 0.6rem; flex-wrap: wrap; padding: 0; margin: 0 0 1rem; li { display: inline-flex; gap: 0.4rem; align-items: center; padding: 0.4rem 0.8rem; border-radius: var(--radius-pill); background: var(--surface-2); color: var(--fg-muted); font-size: var(--fs-sm); font-weight: 700; &.on { background: var(--primary-soft); color: var(--primary); } &.done { color: var(--success); } } }
	.grid { display: grid; gap: 0.8rem; max-width: 520px; label { display: grid; gap: 0.3rem; font-weight: 700; font-size: var(--fs-sm); } select, input[type='file'] { font-weight: 400; padding: 0.5rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); } }
	.btn { display: inline-flex; align-items: center; gap: 0.4rem; justify-content: center; height: 40px; padding: 0 1rem; border-radius: var(--radius-sm); border: 0; font-weight: 700; font-size: var(--fs-sm); width: fit-content; text-decoration: none; &.primary { background: var(--primary); color: var(--primary-fg); } &:disabled { opacity: 0.5; cursor: not-allowed; } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); }
	.ok { display: flex; gap: 0.5rem; align-items: center; color: var(--success); font-weight: 600; }
	.info { font-size: var(--fs-sm); }
	.banner { display: flex; gap: 0.6rem; align-items: center; padding: 0.8rem 1rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); margin-bottom: 0.8rem; :global(svg) { flex-shrink: 0; } &.wait { background: var(--info-bg); color: var(--info); } &.ok { background: var(--success-bg); } :global(.spin) { animation: spin 1s linear infinite; } }
	@keyframes spin { to { transform: rotate(360deg); } }
</style>
