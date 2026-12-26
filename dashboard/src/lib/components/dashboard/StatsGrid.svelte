<script lang="ts">
	import { ClipboardList, Gauge } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatNumber, formatPercent } from '$lib/utils/format';
	import type { CaseStats } from '$lib/server/analytics';
	import { StatCard } from '$lib/components/shared';

	let { stats }: { stats: CaseStats } = $props();
	const i18n = getI18n();
	const { t } = i18n;
</script>

<div class="grid">
	<StatCard label={t('dashboard.stats.total')} value={formatNumber(stats.total, i18n.locale)} icon={ClipboardList} />
	<StatCard label={t('dashboard.stats.confidence')} value={formatPercent(stats.avgConfidence, i18n.locale)} icon={Gauge} tone="info" />
</div>

<style lang="scss">
	.grid { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
</style>
