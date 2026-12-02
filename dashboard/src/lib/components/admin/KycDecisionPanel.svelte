<script lang="ts">
	import { enhance } from '$app/forms';
	import { Check, MessageSquareWarning, X } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { toastSuccess } from '$lib/stores/toast';
	import { Card } from '$lib/components/shared';

	/** Décision de l'équipe Kafintech sur un dossier KYC : valider, refuser (motif obligatoire) ou demander un complément. */
	let { form = null, pending, decidedReason = null, status }: { form?: any; pending: boolean; decidedReason?: string | null; status: string } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	let reason = $state('');
	let busy = $state(false);
	const L = (fr: string, e: string) => (en ? e : fr);
</script>

<Card title={L('Décision Kafintech', 'Kafintech decision')} description={L('Le client voit le nouveau statut dès sa prochaine connexion.', 'The client sees the new status on next sign-in.')}>
	{#if form?.error}<p class="msg err" role="alert">{form.error}</p>{/if}
	{#if pending}
		<form method="POST" class="stack" use:enhance={() => { busy = true; return async ({ result, update }) => { if (result.type === 'success') { toastSuccess(L('Décision enregistrée', 'Decision recorded')); reason = ''; } await update({ reset: false }); busy = false; }; }}>
			<label>{L('Motif / commentaire', 'Reason / comment')}
				<textarea name="reason" rows="4" maxlength="500" bind:value={reason} placeholder={L('Obligatoire pour un refus ou un complément', 'Required to reject or request more')}></textarea>
			</label>
			<div class="btns">
				<button class="b ok" formaction="?/approve" disabled={busy}><Check size={16} />{L('Valider', 'Approve')}</button>
				<button class="b ko" formaction="?/reject" disabled={busy || !reason.trim()}><X size={16} />{L('Refuser', 'Reject')}</button>
			</div>
			<button class="b ghost" formaction="?/request" disabled={busy || reason.trim().length < 5}><MessageSquareWarning size={16} />{L('Demander un complément', 'Request more information')}</button>
		</form>
	{:else}
		<p class="muted">{L('Aucune décision en attente sur ce dossier.', 'No decision pending on this file.')}</p>
		{#if decidedReason}<blockquote>{decidedReason}</blockquote>{/if}
	{/if}
</Card>

<style lang="scss">
	.stack { display: grid; gap: 0.7rem; }
	label { display: grid; gap: 0.3rem; font-size: var(--fs-xs); font-weight: 700; color: var(--fg-muted); }
	textarea { padding: 0.6rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; font-size: var(--fs-sm); resize: vertical; }
	.btns { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
	.b { display: inline-flex; align-items: center; justify-content: center; gap: 0.35rem; height: 40px; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font-weight: 700; font-size: var(--fs-sm); cursor: pointer;
		&.ok { background: var(--success); border-color: var(--success); color: #fff; } &.ko { background: var(--danger); border-color: var(--danger); color: #fff; } &.ghost { border-style: dashed; } &:disabled { opacity: 0.5; cursor: not-allowed; } }
	.msg.err { color: var(--danger); background: var(--danger-bg); padding: 0.6rem 0.8rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); margin-bottom: 0.7rem; }
	blockquote { margin: 0.6rem 0 0; padding: 0.6rem 0.8rem; border-left: 3px solid var(--border-strong); background: var(--surface-2); font-size: var(--fs-sm); }
</style>
