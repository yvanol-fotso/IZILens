<script lang="ts">
	import { enhance } from '$app/forms';
	import { BadgeCheck, CircleDot, Rocket } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { LivenessLauncher } from '$lib/components/liveness';
	import { Badge, Card } from '$lib/components/shared';

	/**
	 * Passage en Live : (1) l'organisation dépose sa propre pièce d'identité (recto/verso selon le document),
	 * (2) fait son liveness, (3) l'équipe Kafintech valide l'IDENTITÉ de l'organisation, (4) elle choisit un forfait en facturation
	 * et sa clé Live est générée. Les messages « validé par Kafintech » n'apparaissent que dans ce parcours.
	 */
	let { credits, documents, form }: { credits: Record<string, any>; documents: { value: string; label: string }[]; form?: Record<string, any> | null } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const st = $derived(credits.live_status as string);
	const onboarding = $derived(credits.onboarding as { case_id: string; status: string; decision_reason?: string } | null);
	let busy = $state(false);
	let doc = $state(documents[0]?.value ?? '');
	// Le passeport n'a qu'une page ; cartes d'identité et titres de séjour ont un recto et un verso.
	const hasBack = $derived(!doc.split(':')[1]?.startsWith('passport'));
	const step = $derived(st === 'sandbox' || st === 'identity_rejected' ? 1 : st === 'identity_pending' ? 2 : 3);
</script>

<Card title={L('Passer en production (Live)', 'Go live')} description={L('Validez l’identité de votre organisation, puis choisissez un forfait : votre clé Live est alors générée.', 'Verify your organization’s identity, then pick a plan: your Live key is then generated.')}>
	<ol class="steps">
		<li class:on={step === 1} class:done={step > 1}><CircleDot size={16} />{L('1. Pièce d’identité', '1. ID document')}</li>
		<li class:on={step === 2} class:done={step > 2}><CircleDot size={16} />{L('2. Liveness et validation Kafintech', '2. Liveness & Kafintech review')}</li>
		<li class:on={step === 3}><CircleDot size={16} />{L('3. Forfait et clé Live', '3. Plan & Live key')}</li>
	</ol>

	{#if form?.error}<p class="err" role="alert">{form.error}</p>{/if}

	{#if step === 1}
		{#if st === 'identity_rejected'}<p class="err">{L('Votre identité a été refusée par Kafintech', 'Kafintech rejected your identity')}{onboarding?.decision_reason ? ` : ${onboarding.decision_reason}` : ''}. {L('Déposez à nouveau vos documents.', 'Please upload your documents again.')}</p>{/if}
		<form method="POST" action="?/identity" enctype="multipart/form-data" class="grid" use:enhance={() => { busy = true; return async ({ update }) => { await update({ reset: false }); busy = false; }; }}>
			<label>{L('Document', 'Document')}
				<select name="document" bind:value={doc} required>{#each documents as d (d.value)}<option value={d.value}>{d.label}</option>{/each}</select>
			</label>
			<label>{hasBack ? L('Recto', 'Front') : L('Page d’identité', 'Identity page')}<input type="file" name="front" accept="image/jpeg,image/png" required /></label>
			{#if hasBack}<label>{L('Verso', 'Back')}<input type="file" name="back" accept="image/jpeg,image/png" /></label>{/if}
			<button class="btn primary" type="submit" disabled={busy}>{busy ? L('Envoi…', 'Sending…') : L('Envoyer mon identité', 'Submit my identity')}</button>
		</form>
	{:else if step === 2}
		<p class="info"><Badge tone="info" dot>{L('En attente de validation Kafintech', 'Waiting for Kafintech review')}</Badge> {L('Ajoutez votre liveness (lien/QR ou vidéo). L’équipe Kafintech compare ensuite votre pièce, votre photo et votre vidéo, puis valide votre identité.', 'Add your liveness (link/QR or video). The Kafintech team then compares your document, photo and video, and validates your identity.')}</p>
		{#if onboarding}<LivenessLauncher fixedCase={onboarding.case_id} form={form?.mode ? form : null} />{/if}
	{:else if st === 'identity_approved'}
		<p class="ok"><BadgeCheck size={18} />{L('Identité validée par Kafintech. Il reste à choisir un forfait dans la facturation : votre clé Live sera générée immédiatement.', 'Identity approved by Kafintech. Pick a plan in Billing: your Live key is generated immediately.')}</p>
		<a class="btn primary" href="/app/billing"><Rocket size={16} />{L('Choisir un forfait', 'Choose a plan')}</a>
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
</style>
