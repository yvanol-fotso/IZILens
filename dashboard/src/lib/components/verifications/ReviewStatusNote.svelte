<script lang="ts">
	import { CircleCheck, CircleX, Clock, Hourglass } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { Card } from '$lib/components/shared';

	/**
	 * Côté client : aucune décision à prendre. L'équipe Kafintech vérifie les dossiers et change les statuts ;
	 * le client dépose et consulte l'avancement.
	 */
	let { status, reason = null }: { status: string; reason?: string | null } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const kind = $derived(
		status === 'verified' || status === 'approved' ? 'ok' : status === 'not_verified' || status === 'rejected' ? 'ko' : status === 'manual_review' ? 'review' : status === 'action_required' ? 'action' : 'wait'
	);
	const txt = $derived({
		title: en ? 'Verification by Kafintech' : 'Vérification par Kafintech',
		ok: en ? 'This file has been verified and approved by the Kafintech team.' : 'Ce dossier a été vérifié et validé par l’équipe Kafintech.',
		ko: en ? 'This file was reviewed and rejected by the Kafintech team.' : 'Ce dossier a été examiné et refusé par l’équipe Kafintech.',
		review: en ? 'Your file is being reviewed by the Kafintech team. The status will update here once processed.' : 'Votre dossier est en cours de vérification par l’équipe Kafintech. Le statut sera mis à jour ici dès le traitement.',
		action: en ? 'The Kafintech team needs additional information on this file.' : 'L’équipe Kafintech a besoin d’un complément pour ce dossier.',
		wait: en ? 'Automatic analysis in progress. The file then goes to the Kafintech team.' : 'Analyse automatique en cours. Le dossier est ensuite transmis à l’équipe Kafintech.',
		reason: en ? 'Message from the team' : 'Message de l’équipe'
	});
</script>

<Card title={txt.title}>
	<div class="note {kind}">
		{#if kind === 'ok'}<CircleCheck size={22} />{:else if kind === 'ko'}<CircleX size={22} />{:else if kind === 'wait'}<Hourglass size={22} />{:else}<Clock size={22} />{/if}
		<p>{txt[kind]}</p>
	</div>
	{#if reason && (kind === 'ko' || kind === 'action')}<blockquote><small>{txt.reason}</small>{reason}</blockquote>{/if}
</Card>

<style lang="scss">
	.note { display: flex; gap: 0.7rem; align-items: flex-start; p { margin: 0; font-size: var(--fs-sm); line-height: 1.5; }
		&.ok { color: var(--success); } &.ko { color: var(--danger); } &.review, &.action { color: var(--warning); } &.wait { color: var(--info); } }
	blockquote { margin: 0.9rem 0 0; padding: 0.6rem 0.8rem; border-left: 3px solid var(--border-strong); background: var(--surface-2); font-size: var(--fs-sm); small { display: block; color: var(--fg-muted); font-size: var(--fs-xs); font-weight: 700; margin-bottom: 0.15rem; } }
</style>
