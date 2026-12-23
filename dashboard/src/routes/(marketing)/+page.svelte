<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { ApiSection, FinalCta, Hero, HowItWorks, Presentation, PricingSection, SectorsSection, SecuritySection, ServicesSection, WhyUs } from '$lib/components/home';
	import { Partners, PhotoBanner, PhotoMarquee, PhotoMosaic, PhotoStrip } from '$lib/components/marketing';
	const { t } = getI18n();
</script>

<svelte:head>
	<title>IZI LENS — {t('site.slogan')}</title>
	<meta name="description" content={t('home.hero.text1')} />
</svelte:head>

<Hero />
<Partners compact />
<Presentation />
<PhotoBanner id="faceScan" scan />
<ServicesSection />
<PhotoStrip ids={['payment', 'fingerprint', 'airport', 'developer']} />
<WhyUs />
<HowItWorks />
<SectorsSection />
<PhotoMosaic ids={['business', 'night', 'scanId', 'passport', 'verify']} />
<ApiSection />
<SecuritySection />
<PricingSection />
<PhotoMarquee ids={['payment', 'fingerprint', 'airport', 'developer', 'night', 'business', 'faceScan', 'verify', 'flow', 'scanId', 'passport']} />
<FinalCta />
