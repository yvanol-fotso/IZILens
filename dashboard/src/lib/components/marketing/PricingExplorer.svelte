<script lang="ts">
	import { Activity, Building2, Code, Fingerprint, Headset, IdCard, ShieldAlert, ShieldCheck, SlidersHorizontal, TrendingDown } from '@lucide/svelte';
	import { page } from '$app/state';
	import { DEFAULT_PRICING_GRID, type Currency, type Cycle, type PriceGrid, type Unit } from '$lib/config/pricing';
	import { quoteHref } from '$lib/config/services';
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import PlanCards from '$lib/components/billing/PlanCards.svelte';
	import PriceControls from '$lib/components/billing/PriceControls.svelte';
	import UsageRates from '$lib/components/billing/UsageRates.svelte';
	import { Button } from '$lib/components/shared';
	import { formatPrice, unitPrice } from '$lib/utils/billing';

	let { data = DEFAULT_PRICING_GRID }: { data?: PriceGrid } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).rates);

	type Module = keyof typeof mkFr.rates.modules;
	const modules: { id: Module; icon: typeof IdCard; unit: Unit | null; quote: string }[] = [
		{ id: 'kyc', icon: IdCard, unit: 'kyc', quote: 'kyc' },
		{ id: 'kyb', icon: Building2, unit: 'kyb', quote: 'kyb' },
		{ id: 'liveness', icon: Fingerprint, unit: 'biometrics', quote: 'liveness' },
		{ id: 'aml', icon: ShieldAlert, unit: null, quote: 'other' },
		{ id: 'monitoring', icon: Activity, unit: 'monitoring', quote: 'monitoring' },
		{ id: 'api', icon: Code, unit: null, quote: 'api' }
	];
	const benefitIcons = [TrendingDown, SlidersHorizontal, Headset, ShieldCheck];

	const wanted = page.url.searchParams.get('service');
	let selected = $state<Module>(modules.find((m) => m.id === wanted)?.id ?? 'kyc');
	let currency = $state<Currency>('CAD');
	let cycle = $state<Cycle>('monthly');
	const current = $derived(modules.find((m) => m.id === selected)!);

	const money = (v: number) => formatPrice(v, currency, i18n.locale);
</script>

<PriceControls bind:currency bind:cycle />

<div class="top">
	<nav aria-label={c.modulesTitle}>
		<h2>{c.modulesTitle}</h2>
		<p>{c.modulesText}</p>
		{#each modules as m (m.id)}
			{@const Icon = m.icon}
			<button type="button" class:on={selected === m.id} aria-pressed={selected === m.id} onclick={() => (selected = m.id)}><Icon size={18} />{c.modules[m.id]}</button>
		{/each}
	</nav>

	<div>
		<p class="chosen" aria-live="polite">
			<b>{c.modules[selected]}</b> —
			{#if current.unit}{c.from} {money(unitPrice(data, current.unit, currency))} {c.tiles[current.unit].per}
			{:else}{selected === 'aml' ? c.amlNote : c.apiNote}{/if}
			<a href={quoteHref([current.quote])}>{c.quote}</a>
		</p>
		<PlanCards {data} {currency} {cycle}>
			{#snippet action(plan)}
				<Button href={plan === 'enterprise' ? quoteHref([current.quote]) : '/register'} variant={plan === 'business' ? 'brand' : 'outline'} block>{c.plans[plan].cta}</Button>
			{/snippet}
		</PlanCards>
		{#if data.integration_fee.enabled}<p class="fee">{c.integration} : {money(data.integration_fee.amounts[currency])}</p>{/if}
	</div>
</div>

<section class="usage">
	<div><h2>{c.usageTitle}</h2><p>{c.usageText}</p></div>
	<UsageRates {data} {currency} highlight={current.unit} />
</section>

<ul class="benefits">
	{#each c.benefits as b, i (b.title)}
		{@const Icon = benefitIcons[i]}
		<li><Icon size={24} /><div><b>{b.title}</b><p>{b.text}</p></div></li>
	{/each}
</ul>

<style lang="scss">
	.top { display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 1.2rem; align-items: start; }
	nav { display: grid; gap: 0.35rem; padding: 1.2rem; background: var(--primary-soft); border-radius: var(--radius-lg); h2 { font-size: var(--fs-lg); } p { font-size: var(--fs-sm); color: var(--fg-muted); margin-bottom: 0.5rem; } }
	nav button { display: flex; gap: 0.6rem; align-items: center; text-align: left; padding: 0.65rem; border: 1.5px solid transparent; border-radius: var(--radius-sm); background: none; color: var(--fg); font-weight: 700; font-size: var(--fs-sm); :global(svg) { flex-shrink: 0; color: var(--primary); } &.on { background: var(--surface); border-color: var(--primary); } }
	.chosen { padding: 0.8rem 1rem; margin-bottom: 1.2rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); font-size: var(--fs-sm); a { margin-left: 0.8rem; font-weight: 700; text-decoration: underline; } }
	.fee { margin-top: 0.8rem; font-size: var(--fs-sm); color: var(--fg-muted); }
	.usage { display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 1.2rem; margin-top: 2.2rem; h2 { font-size: var(--fs-xl); } p { font-size: var(--fs-sm); color: var(--fg-muted); } }
	.benefits { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1rem; margin-top: 2rem; padding: 1.3rem; background: var(--primary-soft); border-radius: var(--radius-lg); li { display: flex; gap: 0.7rem; :global(svg) { flex-shrink: 0; color: var(--primary); } b { font-size: var(--fs-sm); } p { font-size: var(--fs-xs); color: var(--fg-muted); } } }
	@media (max-width: 860px) { .top, .usage { grid-template-columns: 1fr; } }
</style>
