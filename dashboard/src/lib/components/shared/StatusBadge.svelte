<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import Badge from './Badge.svelte';
	let { status, staff = false }: { status: string; staff?: boolean } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	// Équipe Kafintech : libellés de traitement (le client voit « en cours de vérification »).
	const staffLabels: Record<string, [string, string]> = { manual_review: ['À traiter', 'To review'], action_required: ['En attente du client', 'Awaiting client'] };
	const label = $derived(staff && staffLabels[status] ? staffLabels[status][i18n.locale === 'en' ? 1 : 0] : t(`status.${status}`));
	const tones: Record<string, 'success' | 'warning' | 'danger' | 'info' | 'neutral'> = {
		verified: 'success', manual_review: 'warning', not_verified: 'danger', processing: 'info', in_progress: 'info',
		action_required: 'warning', created: 'neutral', failed: 'danger', expired: 'neutral', done: 'success', unreadable: 'warning'
	};
</script>

<Badge tone={tones[status] ?? 'neutral'} dot>{label}</Badge>
