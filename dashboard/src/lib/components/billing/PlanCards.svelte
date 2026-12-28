<script lang="ts">
	import type { Snippet } from 'svelte';
	import { Check } from '@lucide/svelte';
	import { PLANS, type Currency, type Cycle, type Plan, type PriceGrid } from '$lib/config/pricing';
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { formatPrice } from '$lib/utils/billing';

	/** Cartes des forfaits, communes au site public et à la facturation de l'application. */
	let { data, currency, cycle, action }: { data: PriceGrid; currency: Currency; cycle: Cycle; action: Snippet<[Plan]> } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).rates);
	const money = (v: number) => formatPrice(v, currency, i18n.locale);
</script>

<div class="plans">
	{#each PLANS as plan (plan)}
		<article class:popular={plan === 'business'}>
			{#if plan === 'business'}<span class="tag">{c.popular}</span>{/if}
			<h3>{t(`rx.o.${plan}`)}</h3>
			<p class="aud">{c.plans[plan].audience}</p>
			<p class="price">
				{#if plan === 'enterprise'}<small>{c.from}</small>{/if}
				<strong>{money(data.plans[plan][cycle][currency])}</strong>
				<span>/ {cycle === 'annual' ? t('marketing.pricing.perYear') : t('marketing.pricing.perMonth')}</span>
			</p>
			<p class="aud">{plan === 'enterprise' ? c.custom : c.plusUsage}</p>
			<ul>
				{#each c.plans[plan].features as f (f)}<li><Check size={15} />{f}</li>{/each}
				{#if data.plans[plan].minimum_commitment[currency]}<li><Check size={15} />{t('adm.pricing.minimum')} : {money(data.plans[plan].minimum_commitment[currency])}</li>{/if}
			</ul>
			{@render action(plan)}
		</article>
	{/each}
</div>

<style lang="scss">
	.plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1rem; padding-top: 0.7rem; }
	article { position: relative; display: flex; flex-direction: column; gap: 0.5rem; padding: 1.5rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); &.popular { border: 2px solid var(--primary); box-shadow: var(--shadow-md); } h3 { font-size: var(--fs-xl); } ul { display: grid; gap: 0.45rem; margin: 0.6rem 0 1rem; flex: 1; align-content: start; } li { display: flex; gap: 0.5rem; font-size: var(--fs-sm); :global(svg) { flex-shrink: 0; margin-top: 3px; color: var(--success); } } }
	.tag { position: absolute; top: -0.7rem; left: 50%; transform: translateX(-50%); padding: 0.15rem 0.8rem; white-space: nowrap; background: var(--primary); color: var(--primary-fg); border-radius: var(--radius-pill); font-size: var(--fs-xs); font-weight: 700; }
	.aud { font-size: var(--fs-sm); color: var(--fg-muted); min-height: 1.4em; }
	.price { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.35rem; small { width: 100%; color: var(--fg-muted); } strong { font-size: 1.7rem; font-weight: 800; } span { font-size: var(--fs-sm); color: var(--fg-muted); } }
</style>
