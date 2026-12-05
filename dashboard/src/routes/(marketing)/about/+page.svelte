<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { EcosystemGrid, LeadershipAmbition, StorySection } from '$lib/components/about';
	import { PageHero } from '$lib/components/shared';
	import { Photo, PhotoStrip } from '$lib/components/marketing';
	const { t, list } = getI18n();
</script>

<svelte:head><title>{t('nav.about')} · IZI LENS</title><meta name="description" content={list('about.story')[0]} /></svelte:head>

<PageHero kicker={t('about.hero.kicker')} title={t('about.hero.title')}>
	{#snippet media()}
		<Photo id="night" ratio="8/7" fx="zoom" loading="eager" />
	{/snippet}
</PageHero>
<StorySection />
<EcosystemGrid />
<PhotoStrip ids={['payment', 'passport', 'verify']} />
<LeadershipAmbition />
