<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { EcosystemGrid, LeadershipAmbition, StorySection } from '$lib/components/about';
	import { PageHero } from '$lib/components/shared';
	import { Partners, PhotoBanner, PhotoMarquee, PhotoMosaic, PhotoStrip } from '$lib/components/marketing';
	const { t, list } = getI18n();
</script>

<svelte:head><title>{t('nav.about')} · IZI LENS</title><meta name="description" content={list('about.story')[0]} /></svelte:head>

<PageHero kicker={t('about.hero.kicker')} title={t('about.hero.title')} />
<StorySection />
<PhotoBanner id="business" ratio="21/9" />
<EcosystemGrid />
<Partners />
<PhotoStrip ids={['airport', 'payment', 'developer']} />
<LeadershipAmbition />
