<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { DevGuide, Webhooks } from '$lib/components/developers';
	import { PageHeader } from '$lib/components/shared';
	let { data, form } = $props();
	const { t } = getI18n();
</script>

<svelte:head><title>{t('developers.title')} · IZI LENS</title></svelte:head>
<PageHeader title={t('developers.title')} subtitle={t('developers.subtitle')} />
<div class="wrap">
	<DevGuide apiBase={data.apiBase} healthy={data.healthy} credits={data.credits} coverage={data.coverage} />
	<Webhooks hooks={data.hooks} deliveries={data.deliveries} open={data.open} {form} />
</div>

<style>
	.wrap { max-width: 980px; display: grid; gap: 1.2rem; }
</style>
