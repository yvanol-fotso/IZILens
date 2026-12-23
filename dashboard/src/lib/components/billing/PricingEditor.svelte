<script lang="ts">
	import { enhance } from '$app/forms';
	import { invalidateAll } from '$app/navigation';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { toastSuccess } from '$lib/stores/toast';
	import type { FormState } from '$lib/types';
	import { Button, Card, FormAlert, Input, Switch, Textarea } from '$lib/components/shared';
	import { type PriceGrid, type Plan, type Service } from '$lib/utils/billing';
	import { DEFAULT_PRICING_GRID } from '$lib/config/pricing';

	let { pricing = DEFAULT_PRICING_GRID, currencies = ['CAD'], form = null, canWrite = false, stepUp = true }: { pricing: any; currencies: string[]; form?: FormState | null; canWrite: boolean; stepUp?: boolean } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	let loading = $state(false);
	const err = (k: string) => (form?.errors?.[k] ? t(form.errors[k]) : undefined);

	const plans: Plan[] = ['starter', 'business', 'enterprise'];
	const services: Service[] = ['kyc', 'kyb', 'biometrics', 'data_check'];
	
	let grid = $state<PriceGrid>(structuredClone($state.snapshot(pricing) ?? DEFAULT_PRICING_GRID));
	
	for (const p of plans) {
		grid.plans[p] ??= { monthly: {}, annual: {}, minimum_commitment: {} };
		grid.plans[p].monthly ??= {};
		grid.plans[p].annual ??= {};
		grid.plans[p].minimum_commitment ??= {};
	}
	for (const s of services) grid.usage[s] ??= {};
	grid.options ??= { monitoring_monthly: {} }; 
	grid.integration_fee ??= { enabled: false, amounts: {} };

</script>

<form method="POST" action="?/save" class="stack" use:enhance={() => { loading = true; return async ({ result, update }) => { if (result.type === 'success') { toastSuccess(t('rx.ui.done')); await invalidateAll(); } await update({ reset: false }); loading = false; }; }}>
	<FormAlert {form} />
	<p class="ver">{t('adm.pricing.version')} <b>{pricing?.version ?? '—'}</b> · {t('adm.pricing.effective')} <b>{pricing?.effective_from ?? '—'}</b></p>

	{#snippet matrix(title: string, hint: string | undefined, rows: { label: string; path: string; get: Record<string, number> }[])}
		<Card {title} description={hint}>
			<div class="mx"><table>
				<thead><tr><th></th>{#each currencies as c (c)}<th>{c}</th>{/each}</tr></thead>
				<tbody>{#each rows as r (r.path)}<tr><th scope="row">{r.label}</th>{#each currencies as c (c)}<td><input type="number" step="0.01" min="0" name="p:{r.path}.{c}" bind:value={r.get[c]} disabled={!canWrite} aria-label="{r.label} {c}" /></td>{/each}</tr>{/each}</tbody>
			</table></div>
		</Card>
	{/snippet}

	{@render matrix(t('adm.pricing.subscriptions'), t('adm.pricing.currencyNote'), plans.flatMap((p) => [{ label: `${t(`rx.o.${p}`)} · ${t('rx.o.monthly')}`, path: `plans.${p}.monthly`, get: grid.plans[p].monthly }, { label: `${t(`rx.o.${p}`)} · ${t('rx.o.annual')}`, path: `plans.${p}.annual`, get: (grid.plans[p].annual ??= {}) }]))}
	{@render matrix(t('adm.pricing.enterpriseMin'), t('adm.pricing.enterpriseMinHint'), [{ label: t('rx.o.enterprise'), path: 'plans.enterprise.minimum_commitment', get: (grid.plans.enterprise.minimum_commitment ??= {}) }])}
	{@render matrix(t('adm.pricing.unit'), undefined, services.map((s) => ({ label: t(`rx.o.${s}`), path: `usage.${s}`, get: grid.usage[s] })))}
	{@render matrix(t('adm.pricing.options'), undefined, [{ label: t('rx.o.monitoring'), path: 'options.monitoring_monthly', get: grid.options.monitoring_monthly }])}
	{@render matrix(t('adm.pricing.integration'), t('adm.pricing.integrationHint'), [{ label: t('adm.pricing.integrationFee'), path: 'integration_fee.amounts', get: grid.integration_fee.amounts }])}
	<Card><Switch name="integration_enabled" label={t('adm.pricing.integrationEnabled')} bind:checked={grid.integration_fee.enabled} disabled={!canWrite} /></Card>

	{#if canWrite}
		<Card title={t('rx.ui.confirmChange')} description={t('adm.pricing.noRetro')}>
			<div class="stack">
				<Input label={t('adm.pricing.effectiveFrom')} name="effective_from" type="date" />
				<Textarea label="{t('rx.ui.reason')} *" name="reason" error={err('reason')} />
				{#if stepUp}<Input label="{t('rx.ui.stepUp')} *" name="step_up_code" inputmode="numeric" maxlength={6} autocomplete="one-time-code" hint={t('rx.ui.stepUpHint')} error={err('step_up_code')} />{/if}
				<div><Button type="submit" variant="brand" {loading}>{t('adm.pricing.publish')}</Button></div>
			</div>
		</Card>
	{/if}
</form>

<style lang="scss">
	.ver { color: var(--fg-muted); font-size: var(--fs-sm); }
	.mx { overflow-x: auto; } table { min-width: 560px; font-size: var(--fs-sm); } th, td { padding: 0.4rem 0.5rem; text-align: left; } thead th { color: var(--fg-muted); font-size: var(--fs-xs); } tbody th { font-weight: 700; white-space: nowrap; }
	td input { width: 100%; min-width: 80px; padding: 0.5rem 0.6rem; border: 1.5px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); text-align: right; font-variant-numeric: tabular-nums; &:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px var(--ring); } &:disabled { opacity: 0.6; } }
</style>