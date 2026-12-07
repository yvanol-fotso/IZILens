<script lang="ts">
	import { enhance } from '$app/forms';
	import { BadgeCheck, CircleDot, Rocket } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { LivenessLauncher } from '$lib/components/liveness';
	import { Badge, Card } from '$lib/components/shared';

	let { credits, plans, documents, form }: { credits: Record<string, any>; plans: Record<string, any>[]; documents: { value: string; label: string }[]; form?: Record<string, any> | null } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const st = $derived(credits.live_status as string);
	const approved = $derived(st === 'identity_approved' || st === 'live');
	const onboarding = $derived(credits.onboarding as { case_id: string; status: string; decision_reason?: string } | null);
	let busy = $state<string | null>(null);
	const money = (v: number, cur: string) => new Intl.NumberFormat(en ? 'en-GB' : 'fr-FR', { style: 'currency', currency: cur, maximumFractionDigits: 0 }).format(v);
	const enh = (key: string) => () => { busy = key; return async ({ update }: any) => { await update({ reset: false }); busy = null; }; };
	const step = $derived(st === 'sandbox' || st === 'identity_rejected' ? 1 : st === 'identity_pending' ? 2 : 3);
</script>

<Card title={L('Passer en production (Live)', 'Go live')} description={L('Trois étapes : valider votre identité, puis choisir un forfait, puis utiliser votre clé Live.', 'Three steps: verify your identity, pick a plan, then use your Live key.')}>
	<ol class="steps">
		<li class:on={step === 1} class:done={step > 1}><CircleDot size={16} />{L('1. Votre pièce d’identité', '1. Your ID document')}</li>
		<li class:on={step === 2} class:done={step > 2}><CircleDot size={16} />{L('2. Liveness et validation Kafintech', '2. Liveness & Kafintech review')}</li>
		<li class:on={step === 3}><CircleDot size={16} />{L('3. Forfait et clé Live', '3. Plan & Live key')}</li>
	</ol>

	{#if form?.error}<p class="err" role="alert">{form.error}</p>{/if}

	{#if step === 1}
		{#if st === 'identity_rejected'}<p class="err">{L('Votre identité a été refusée', 'Your identity was rejected')}{onboarding?.decision_reason ? ` : ${onboarding.decision_reason}` : ''}. {L('Déposez à nouveau vos documents.', 'Please upload your documents again.')}</p>{/if}
		<form method="POST" action="?/identity" enctype="multipart/form-data" class="grid" use:enhance={enh('identity')}>
			<label>{L('Document', 'Document')}
				<select name="document" required>{#each documents as d (d.value)}<option value={d.value}>{d.label}</option>{/each}</select>
			</label>
			<label>{L('Recto', 'Front')}<input type="file" name="front" accept="image/jpeg,image/png" required /></label>
			<label>{L('Verso (si carte)', 'Back (if card)')}<input type="file" name="back" accept="image/jpeg,image/png" /></label>
			<button class="btn primary" type="submit" disabled={busy === 'identity'}>{busy === 'identity' ? L('Envoi…', 'Sending…') : L('Envoyer mon identité', 'Submit my identity')}</button>
		</form>
	{:else if step === 2}
		<p class="info"><Badge tone="info" dot>{L('En attente', 'Pending')}</Badge> {L('Ajoutez votre liveness (lien/QR ou vidéo). L’équipe Kafintech compare ensuite votre photo, la pièce et la vidéo, puis valide votre compte.', 'Add your liveness (link/QR or video). The Kafintech team then compares your photo, document and video, and validates your account.')}</p>
		{#if onboarding}<LivenessLauncher fixedCase={onboarding.case_id} form={form?.mode ? form : null} />{/if}
	{:else}
		<p class="ok"><BadgeCheck size={18} />{L('Identité validée. Choisissez votre forfait : les crédits sont ajoutés immédiatement et votre clé Live est débloquée.', 'Identity approved. Pick your plan: credits are added immediately and your Live key unlocks.')}</p>
	{/if}

	<div class="plans" class:locked={!approved}>
		{#each plans as p (p.code)}
			<article class:cur={credits.plan_code === p.code}>
				<h3>{p.name}</h3>
				<p class="muted">{p.description}</p>
				<b class="n">{p.credits.toLocaleString(en ? 'en-GB' : 'fr-FR')} {L('crédits', 'credits')}</b>
				<span class="price">{money(p.price, p.currency)}</span>
				<small>{p.modules.filter((m: string) => m !== 'api').join(' · ').toUpperCase()}</small>
				<form method="POST" action="?/subscribe" use:enhance={enh(p.code)}>
					<input type="hidden" name="plan_code" value={p.code} />
					<button class="btn primary" type="submit" disabled={!approved || busy === p.code}><Rocket size={15} />{credits.plan_code === p.code ? L('Recharger', 'Top up') : L('Choisir ce forfait', 'Choose plan')}</button>
				</form>
			</article>
		{/each}
	</div>
	<p class="muted note">{L('Aucun paiement en ligne n’est branché pour le moment : la validation du forfait active immédiatement les crédits ; la facturation est établie par Kafintech.', 'No online payment is connected yet: choosing a plan activates the credits immediately; invoicing is handled by Kafintech.')}</p>
</Card>

<style lang="scss">
	.steps { list-style: none; display: flex; gap: 0.6rem; flex-wrap: wrap; padding: 0; margin: 0 0 1rem; li { display: inline-flex; gap: 0.4rem; align-items: center; padding: 0.4rem 0.8rem; border-radius: var(--radius-pill); background: var(--surface-2); color: var(--fg-muted); font-size: var(--fs-sm); font-weight: 700; &.on { background: var(--primary-soft); color: var(--primary); } &.done { color: var(--success); } } }
	.grid { display: grid; gap: 0.8rem; max-width: 520px; label { display: grid; gap: 0.3rem; font-weight: 700; font-size: var(--fs-sm); } select, input[type='file'] { font-weight: 400; padding: 0.5rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); } }
	.plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.9rem; margin-top: 1.2rem; &.locked { opacity: 0.55; } article { display: grid; gap: 0.4rem; align-content: start; padding: 1rem; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); &.cur { border-color: var(--primary); } h3 { font-size: var(--fs-lg); } .n { font-size: 1.3rem; } .price { color: var(--fg-muted); } } }
	.btn { display: inline-flex; align-items: center; gap: 0.4rem; justify-content: center; height: 40px; padding: 0 1rem; border-radius: var(--radius-sm); border: 0; font-weight: 700; font-size: var(--fs-sm); width: fit-content; &.primary { background: var(--primary); color: var(--primary-fg); } &:disabled { opacity: 0.5; cursor: not-allowed; } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); }
	.ok { display: flex; gap: 0.5rem; align-items: center; color: var(--success); font-weight: 600; }
	.info { font-size: var(--fs-sm); }
	.note { font-size: var(--fs-xs); margin-top: 1rem; }
</style>
