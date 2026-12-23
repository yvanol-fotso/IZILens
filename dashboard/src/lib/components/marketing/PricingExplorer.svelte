<script lang="ts">
	import { Activity, Building2, Check, Code, Database, Fingerprint, Headset, IdCard, ShieldAlert, ShieldCheck, SlidersHorizontal, TrendingDown } from '@lucide/svelte';
	import { page } from '$app/state';
	import { DEFAULT_PRICING_GRID, type Plan, type PriceGrid } from '$lib/config/pricing';
	import { quoteHref } from '$lib/config/services';
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { Button } from '$lib/components/shared';

	let { data = DEFAULT_PRICING_GRID }: { data?: PriceGrid } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).rates);

	type Currency = keyof PriceGrid['usage']['kyc'];
	type Module = keyof typeof mkFr.rates.modules;
	type Unit = keyof typeof mkFr.rates.tiles;
	const currencies: Currency[] = ['CAD', 'USD', 'EUR', 'XOF', 'XAF'];
	const plans: Plan[] = ['starter', 'business', 'enterprise'];
	const modules: { id: Module; icon: typeof IdCard; unit: Unit | null; quote: string }[] = [
		{ id: 'kyc', icon: IdCard, unit: 'kyc', quote: 'kyc' },
		{ id: 'kyb', icon: Building2, unit: 'kyb', quote: 'kyb' },
		{ id: 'liveness', icon: Fingerprint, unit: 'biometrics', quote: 'liveness' },
		{ id: 'aml', icon: ShieldAlert, unit: null, quote: 'other' },
		{ id: 'monitoring', icon: Activity, unit: 'monitoring', quote: 'monitoring' },
		{ id: 'api', icon: Code, unit: null, quote: 'api' }
	];
	const units: { id: Unit; icon: typeof IdCard }[] = [
		{ id: 'kyc', icon: IdCard }, { id: 'kyb', icon: Building2 }, { id: 'biometrics', icon: Fingerprint },
		{ id: 'data_check', icon: Database }, { id: 'monitoring', icon: Activity }
	];
	const benefitIcons = [TrendingDown, SlidersHorizontal, Headset, ShieldCheck];

	const wanted = page.url.searchParams.get('service');
	let selected = $state<Module>(modules.find((m) => m.id === wanted)?.id ?? 'kyc');
	let currency = $state<Currency>('CAD');
	let cycle = $state<'monthly' | 'annual'>('monthly');
	const current = $derived(modules.find((m) => m.id === selected)!);

	const money = (v: number) => {
		const digits = Number.isInteger(v) ? 0 : 2;
		return new Intl.NumberFormat(i18n.locale === 'fr' ? 'fr-CA' : 'en-CA', { style: 'currency', currency, currencyDisplay: 'code', minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v);
	};
	const price = (u: Unit) => (u === 'monitoring' ? data.options.monitoring_monthly[currency] : data.usage[u][currency]);
</script>

<div class="controls">
	<label><span>{t('rx.f.currency')}</span><select bind:value={currency}>{#each currencies as x (x)}<option>{x}</option>{/each}</select></label>
	<label><span>{t('rx.f.billing_cycle')}</span><select bind:value={cycle}><option value="monthly">{t('rx.o.monthly')}</option><option value="annual">{t('rx.o.annual')}</option></select></label>
</div>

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
			{#if current.unit}{c.from} {money(price(current.unit))} {c.tiles[current.unit].per}
			{:else}{selected === 'aml' ? c.amlNote : c.apiNote}{/if}
			<a href={quoteHref([current.quote])}>{c.quote}</a>
		</p>
		<div class="plans">
			{#each plans as plan (plan)}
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
					<Button href={plan === 'enterprise' ? quoteHref([current.quote]) : '/register'} variant={plan === 'business' ? 'brand' : 'outline'} block>{c.plans[plan].cta}</Button>
				</article>
			{/each}
		</div>
		{#if data.integration_fee.enabled}<p class="fee">{c.integration} : {money(data.integration_fee.amounts[currency])}</p>{/if}
	</div>
</div>

<section class="usage">
	<div><h2>{c.usageTitle}</h2><p>{c.usageText}</p></div>
	<ul>
		{#each units as u (u.id)}
			{@const Icon = u.icon}
			<li class:on={current.unit === u.id}>
				<span class="h"><Icon size={18} />{c.tiles[u.id].name}</span>
				<small>{c.from}</small>
				<strong>{money(price(u.id))}</strong>
				<small>{c.tiles[u.id].per}</small>
			</li>
		{/each}
	</ul>
</section>

<ul class="benefits">
	{#each c.benefits as b, i (b.title)}
		{@const Icon = benefitIcons[i]}
		<li><Icon size={24} /><div><b>{b.title}</b><p>{b.text}</p></div></li>
	{/each}
</ul>

<style lang="scss">
	.controls { display: flex; gap: 1rem; justify-content: flex-end; flex-wrap: wrap; margin-bottom: 1.2rem; label { display: grid; gap: 0.3rem; font-size: var(--fs-sm); font-weight: 700; } select { padding: 0.5rem 1rem; border-radius: var(--radius); border: 1px solid var(--border-strong); background: var(--surface); } }
	.top { display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 1.2rem; align-items: start; }
	nav { display: grid; gap: 0.35rem; padding: 1.2rem; background: var(--primary-soft); border-radius: var(--radius-lg); h2 { font-size: var(--fs-lg); } p { font-size: var(--fs-sm); color: var(--fg-muted); margin-bottom: 0.5rem; } }
	nav button { display: flex; gap: 0.6rem; align-items: center; text-align: left; padding: 0.65rem; border: 1.5px solid transparent; border-radius: var(--radius-sm); background: none; color: var(--fg); font-weight: 700; font-size: var(--fs-sm); :global(svg) { flex-shrink: 0; color: var(--primary); } &.on { background: var(--surface); border-color: var(--primary); } }
	.chosen { padding: 0.8rem 1rem; margin-bottom: 1.2rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); font-size: var(--fs-sm); a { margin-left: 0.8rem; font-weight: 700; text-decoration: underline; } }
	.plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1rem; }
	article { position: relative; display: flex; flex-direction: column; gap: 0.5rem; padding: 1.5rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); &.popular { border: 2px solid var(--primary); box-shadow: var(--shadow-md); } h3 { font-size: var(--fs-xl); } ul { display: grid; gap: 0.45rem; margin: 0.6rem 0 1rem; flex: 1; align-content: start; } li { display: flex; gap: 0.5rem; font-size: var(--fs-sm); :global(svg) { flex-shrink: 0; margin-top: 3px; color: var(--success); } } }
	.tag { position: absolute; top: -0.7rem; left: 50%; transform: translateX(-50%); padding: 0.15rem 0.8rem; white-space: nowrap; background: var(--primary); color: var(--primary-fg); border-radius: var(--radius-pill); font-size: var(--fs-xs); font-weight: 700; }
	.aud, .fee { font-size: var(--fs-sm); color: var(--fg-muted); } .aud { min-height: 1.4em; } .fee { margin-top: 0.8rem; }
	.price { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.35rem; small { width: 100%; color: var(--fg-muted); } strong { font-size: 1.7rem; font-weight: 800; } span { font-size: var(--fs-sm); color: var(--fg-muted); } }
	.usage { display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 1.2rem; margin-top: 2.2rem; h2 { font-size: var(--fs-xl); } p { font-size: var(--fs-sm); color: var(--fg-muted); }
		ul { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.7rem; }
		li { display: grid; gap: 0.15rem; align-content: start; padding: 1rem; background: var(--surface); border: 1.5px solid var(--border); border-radius: var(--radius); &.on { border-color: var(--primary); background: var(--primary-soft); } }
		.h { display: flex; gap: 0.4rem; font-weight: 700; font-size: var(--fs-sm); min-height: 2.8em; :global(svg) { flex-shrink: 0; color: var(--primary); } }
		small { font-size: var(--fs-xs); color: var(--fg-muted); } strong { font-size: var(--fs-xl); font-weight: 800; } }
	.benefits { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1rem; margin-top: 2rem; padding: 1.3rem; background: var(--primary-soft); border-radius: var(--radius-lg); li { display: flex; gap: 0.7rem; :global(svg) { flex-shrink: 0; color: var(--primary); } b { font-size: var(--fs-sm); } p { font-size: var(--fs-xs); color: var(--fg-muted); } } }
	@media (max-width: 860px) { .top, .usage { grid-template-columns: 1fr; } }
</style>
