<script lang="ts">
	import { CircleCheck, CircleX, Clock, Hourglass } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Card } from '$lib/components/shared';

	/**
	 * Avancement d'un dossier. Les dossiers des clients finaux sont décidés par l'équipe de l'organisation
	 * (nom + date/heure de la décision) ; seul le dossier d'identité du passage en Live relève de Kafintech.
	 */
	let {
		status,
		reason = null,
		decidedBy = null,
		decidedAt = null,
		platform = false
	}: { status: string; reason?: string | null; decidedBy?: string | null; decidedAt?: string | null; platform?: boolean } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const kind = $derived(
		status === 'verified' || status === 'approved' ? 'ok' : status === 'not_verified' || status === 'rejected' ? 'ko' : status === 'manual_review' ? 'review' : status === 'action_required' ? 'action' : 'wait'
	);
	const who = $derived(platform ? (en ? 'the Kafintech team' : 'l’équipe Kafintech') : decidedBy ?? (en ? 'your team' : 'votre équipe'));
	const at = $derived(decidedAt ? formatDate(decidedAt, i18n.locale, true) : '');
	const suffix = $derived(at ? (en ? ` on ${at}` : ` le ${at}`) : '');
	const txt = $derived({
		title: platform ? (en ? 'Verification by Kafintech' : 'Vérification par Kafintech') : en ? 'Review status' : 'Suivi du dossier',
		ok: en ? `Approved by ${who}${suffix}.` : `Approuvé par ${who}${suffix}.`,
		ko: en ? `Rejected by ${who}${suffix}.` : `Refusé par ${who}${suffix}.`,
		review: platform
			? en ? 'Your file is being reviewed by the Kafintech team. The status will update here once processed.' : 'Votre dossier est en cours de vérification par l’équipe Kafintech. Le statut sera mis à jour ici dès le traitement.'
			: en ? 'Waiting for review by your team.' : 'En attente de vérification par votre équipe.',
		action: platform
			? en ? 'The Kafintech team needs additional information on this file.' : 'L’équipe Kafintech a besoin d’un complément pour ce dossier.'
			: en ? 'Additional information was requested on this file.' : 'Un complément d’information a été demandé pour ce dossier.',
		wait: platform
			? en ? 'Automatic analysis in progress. The file then goes to the Kafintech team.' : 'Analyse automatique en cours. Le dossier est ensuite transmis à l’équipe Kafintech.'
			: en ? 'Automatic analysis in progress. The file is then reviewed by your team.' : 'Analyse automatique en cours. Le dossier est ensuite examiné par votre équipe.',
		reason: en ? 'Reason' : 'Motif'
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
