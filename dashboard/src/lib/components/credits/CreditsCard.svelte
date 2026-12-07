<script lang="ts">
	import { Coins, Rocket } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { Badge } from '$lib/components/shared';

	let { credits }: { credits: Record<string, any> } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const live = $derived(credits.live_status === 'live');
	const low = $derived(credits.credits_balance <= 5);
	const status = $derived(
		({
			sandbox: L('Mode test (sandbox)', 'Test mode (sandbox)'),
			identity_pending: L('Identité en cours de vérification', 'Identity under review'),
			identity_approved: L('Identité validée : choisissez un forfait', 'Identity approved: pick a plan'),
			identity_rejected: L('Identité refusée : à refaire', 'Identity rejected: please redo'),
			live: L('En production (Live)', 'Live')
		} as Record<string, string>)[credits.live_status] ?? credits.live_status
	);
</script>

<section class="card" class:low>
	<span class="ico"><Coins size={22} /></span>
	<div class="bal">
		<small>{L('Crédits restants', 'Credits left')}</small>
		<b>{credits.credits_balance}</b>
		<span class="costs">KYC {credits.costs?.kyc} · Liveness {credits.costs?.liveness} · KYB {credits.costs?.kyb}</span>
	</div>
	<div class="st"><Badge tone={live ? 'success' : 'info'} dot>{status}</Badge>
		{#if !live}<small>{L(`${credits.trial_credits} crédits de test offerts, clé sandbox unique.`, `${credits.trial_credits} free test credits, single sandbox key.`)}</small>{/if}
	</div>
	<a class="go" href="/app/billing"><Rocket size={16} />{live ? L('Recharger', 'Top up') : L('Passer en Live', 'Go live')}</a>
</section>

<style lang="scss">
	.card { display: flex; align-items: center; gap: 1.2rem; flex-wrap: wrap; padding: 1.1rem 1.3rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm); &.low { border-color: var(--warning); } }
	.ico { display: grid; place-items: center; width: 46px; height: 46px; border-radius: 12px; background: var(--primary-soft); color: var(--primary); }
	.bal { display: grid; small { color: var(--fg-muted); font-size: var(--fs-xs); font-weight: 700; } b { font-size: 2rem; line-height: 1.1; } .costs { font-size: var(--fs-xs); color: var(--fg-muted); } }
	.st { display: grid; gap: 0.3rem; flex: 1; min-width: 220px; small { color: var(--fg-muted); font-size: var(--fs-xs); } }
	.go { display: inline-flex; align-items: center; gap: 0.4rem; height: 42px; padding: 0 1.2rem; border-radius: var(--radius-sm); background: var(--primary); color: var(--primary-fg); font-weight: 700; font-size: var(--fs-sm); text-decoration: none; &:hover { background: var(--primary-hover); text-decoration: none; } }
</style>
