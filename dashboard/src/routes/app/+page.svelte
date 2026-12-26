<script lang="ts">
	import { FilePlus2 } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { can } from '$lib/config/permissions';
	import { CreditsCard } from '$lib/components/credits';
	import { ModulesCard, StatsGrid } from '$lib/components/dashboard';
	import { BarChart, Button, Card, PageHeader } from '$lib/components/shared';

	let { data } = $props();
	const { t } = getI18n();
	const user = $derived(data.user);
	const s = $derived(data.stats);
</script>

<PageHeader title={t('dashboard.welcome', { name: user.full_name.split(' ')[0] })} subtitle={t('dashboard.subtitle')}>
	{#snippet actions()}
		{#if can(user.role, 'cases:create')}
			<Button href="/app/verifications/new">{#snippet icon()}<FilePlus2 size={18} />{/snippet}{t('verifications.new')}</Button>
		{/if}
	{/snippet}
</PageHeader>

<div class="page">
	{#if data.credits}<CreditsCard credits={data.credits} />{/if}
	<StatsGrid stats={s} />
	<div class="two">
		<Card title={t('dashboard.volume')}><BarChart data={s.daily} /></Card>
		<ModulesCard {user} />
	</div>
</div>

<style lang="scss">
	.page { display: grid; gap: 1.25rem; }
	.two { display: grid; grid-template-columns: 1.5fr 1fr; gap: 1.25rem; }
	@media (max-width: 960px) { .two { grid-template-columns: 1fr; } }
</style>
