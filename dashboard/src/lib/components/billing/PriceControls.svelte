<script lang="ts">
	import { CURRENCIES, type Currency, type Cycle } from '$lib/config/pricing';
	import { getI18n } from '$lib/i18n/index.svelte';

	let { currency = $bindable('CAD'), cycle = $bindable('monthly') }: { currency?: Currency; cycle?: Cycle } = $props();
	const { t } = getI18n();
</script>

<div class="controls">
	<label><span>{t('rx.f.currency')}</span><select bind:value={currency}>{#each CURRENCIES as x (x)}<option>{x}</option>{/each}</select></label>
	<label><span>{t('rx.f.billing_cycle')}</span><select bind:value={cycle}><option value="monthly">{t('rx.o.monthly')}</option><option value="annual">{t('rx.o.annual')}</option></select></label>
</div>

<style lang="scss">
	.controls { display: flex; gap: 1rem; justify-content: flex-end; flex-wrap: wrap; margin-bottom: 1.2rem; }
	label { display: grid; gap: 0.3rem; font-size: var(--fs-sm); font-weight: 700; }
	select { padding: 0.5rem 1rem; border-radius: var(--radius); border: 1px solid var(--border-strong); background: var(--surface); }
</style>
