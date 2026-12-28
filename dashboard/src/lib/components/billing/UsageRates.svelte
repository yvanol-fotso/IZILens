<script lang="ts">
	import { Activity, Building2, Database, Fingerprint, IdCard } from '@lucide/svelte';
	import { type Currency, type PriceGrid, type Unit } from '$lib/config/pricing';
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { formatPrice, unitPrice } from '$lib/utils/billing';

	/** Prix à l'usage, communs au site public et à la facturation de l'application. */
	let { data, currency, highlight = null }: { data: PriceGrid; currency: Currency; highlight?: Unit | null } = $props();
	const i18n = getI18n();
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).rates);
	const units: { id: Unit; icon: typeof IdCard }[] = [
		{ id: 'kyc', icon: IdCard }, { id: 'kyb', icon: Building2 }, { id: 'biometrics', icon: Fingerprint },
		{ id: 'data_check', icon: Database }, { id: 'monitoring', icon: Activity }
	];
</script>

<ul>
	{#each units as u (u.id)}
		{@const Icon = u.icon}
		<li class:on={highlight === u.id}>
			<span class="h"><Icon size={18} />{c.tiles[u.id].name}</span>
			<small>{c.from}</small>
			<strong>{formatPrice(unitPrice(data, u.id, currency), currency, i18n.locale)}</strong>
			<small>{c.tiles[u.id].per}</small>
		</li>
	{/each}
</ul>

<style lang="scss">
	ul { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.7rem; }
	li { display: grid; gap: 0.15rem; align-content: start; padding: 1rem; background: var(--surface); border: 1.5px solid var(--border); border-radius: var(--radius); &.on { border-color: var(--primary); background: var(--primary-soft); } }
	.h { display: flex; gap: 0.4rem; font-weight: 700; font-size: var(--fs-sm); min-height: 2.8em; :global(svg) { flex-shrink: 0; color: var(--primary); } }
	small { font-size: var(--fs-xs); color: var(--fg-muted); } strong { font-size: var(--fs-xl); font-weight: 800; }
</style>
