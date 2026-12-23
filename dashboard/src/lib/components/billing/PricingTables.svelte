<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { DEFAULT_PRICING_GRID, type Plan } from '$lib/config/pricing';
	import { Card, Button } from '$lib/components/shared';
	import { Check } from '@lucide/svelte';

	let {
		data = DEFAULT_PRICING_GRID,
		currentPlan = null as Plan | null,
		onChoose = undefined as undefined | ((plan: Plan, currency: string, cycle: 'monthly' | 'annual') => void),
		busy = false,
		chooseLabel = ''
	} = $props();
	
	const i18n = getI18n();
	const { t } = i18n;
	const plans: Plan[] = ['starter', 'business', 'enterprise'];
	const currencies = ['CAD', 'USD', 'EUR', 'XOF', 'XAF'];
	
	let selectedCurrency = $state('CAD');
	let cycle = $state<'monthly' | 'annual'>('monthly');

	const money = (v: number) => new Intl.NumberFormat(i18n.locale === 'fr' ? 'fr-CA' : 'en-CA', { 
		style: 'currency', 
		currency: selectedCurrency, 
		minimumFractionDigits: Number.isInteger(v) ? 0 : 2,
		maximumFractionDigits: Number.isInteger(v) ? 0 : 2
	}).format(v);

	const getPrice = (plan: Plan) => {
		const p = data.plans[plan];
		if (!p) return 0;
		return cycle === 'annual' ? (p.annual?.[selectedCurrency] ?? p.monthly[selectedCurrency] * 12) : p.monthly[selectedCurrency];
	};
</script>

<div class="pricing-section">
	<div class="header-controls">
		<label>
			<span>{t('rx.f.currency')}</span>
			<select bind:value={selectedCurrency}>
				{#each currencies as c}<option>{c}</option>{/each}
			</select>
		</label>
		<label>
			<span>{t('rx.f.billing_cycle')}</span>
			<select bind:value={cycle}>
				<option value="monthly">{t('rx.o.monthly')}</option>
				<option value="annual">{t('rx.o.annual')}</option>
			</select>
		</label>
	</div>

	<div class="plans-grid">
		{#each plans as plan (plan)}
			<Card class="plan-card {plan === 'business' ? 'popular' : ''}">
				<h3>{t(`rx.o.${plan}`)}</h3>
				<div class="price">
					<strong>{money(getPrice(plan))}</strong>
					<span>/{cycle === 'annual' ? t('marketing.pricing.perYear') : t('marketing.pricing.perMonth')}</span>
				</div>
				<ul class="features">
					{#each ['kyc', 'kyb', 'biometrics'] as s (s)}
						<li><Check size={16} /> {t(`rx.o.${s}`)} : {money(data.usage?.[s]?.[selectedCurrency] ?? 0)} / {t('adm.pricing.unitShort')}</li>
					{/each}
					{#if plan === 'enterprise'}<li><Check size={16} /> {t('adm.pricing.minimum')} : {money(data.plans[plan].minimum_commitment?.[selectedCurrency] ?? 0)}</li>{/if}
				</ul>
				{#if onChoose}
					<Button variant={plan === 'business' ? 'brand' : 'outline'} block disabled={busy || currentPlan === plan} onclick={() => onChoose(plan, selectedCurrency, cycle)}>
						{currentPlan === plan ? t('marketing.pricing.included') : chooseLabel}
					</Button>
				{:else}
					<Button href="/register" variant={plan === 'business' ? 'brand' : 'outline'} block>
						{plan === 'enterprise' ? t('marketing.pricing.contact') : t('marketing.pricing.start')}
					</Button>
				{/if}
			</Card>
		{/each}
	</div>

</div>

<style lang="scss">
	.pricing-section { padding: 2rem 0; }
	.header-controls { display: flex; justify-content: center; gap: 1rem; margin-bottom: 2rem; }
	.header-controls label { display: flex; flex-direction: column; font-size: var(--fs-sm); font-weight: 700; gap: 0.3rem; }
	.header-controls select { padding: 0.5rem 1rem; border-radius: var(--radius); border: 1px solid var(--border-strong); background: var(--surface); }
	
	.plans-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1.5rem; margin-bottom: 3rem; align-items: stretch; }
	
	.plan-card { display: flex; flex-direction: column; gap: 1rem; position: relative; }
	:global(.plan-card.popular) { border: 2px solid var(--primary); box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12); }
	
	.plan-card h3 { margin: 0; font-size: var(--fs-xl); }
	.price { margin: 1rem 0; }
	.price strong { font-size: 2.5rem; font-weight: 800; letter-spacing: -0.03em; }
	.price span { color: var(--fg-muted); font-size: var(--fs-sm); }
	.features { list-style: none; padding: 0; margin: 0 0 1.5rem 0; display: grid; gap: 0.6rem; }
	.features li { display: flex; align-items: center; gap: 0.5rem; font-size: var(--fs-sm); color: var(--fg-muted); }
	
</style>