<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { ApiSection, FinalCta, Hero, HowItWorks, Presentation, PricingSection, SectorsSection, SecuritySection, ServicesSection, WhyUs } from '$lib/components/home';
	import { FileCheck2, Fingerprint, ScanFace, ShieldCheck } from '@lucide/svelte';
	import { PhotoBanner, PhotoStrip } from '$lib/components/marketing';
	const { t } = getI18n();
	const checks = [
		{ k: 'demoDocument', icon: FileCheck2 }, { k: 'demoFace', icon: Fingerprint }, { k: 'demoLiveness', icon: ScanFace }, { k: 'demoRisk', icon: ShieldCheck }
	];
</script>

<svelte:head>
	<title>IZI LENS — {t('site.slogan')}</title>
	<meta name="description" content={t('home.hero.text1')} />
</svelte:head>

<Hero />
<Presentation />
<ServicesSection />

<PhotoBanner id="faceScan" scan>
	<ul class="checks">
		{#each checks as c, i (c.k)}
			{@const Icon = c.icon}
			<li style="--d: {0.8 + i * 0.7}s" class:final={i === checks.length - 1}><Icon size={18} />{t(`home.hero.${c.k}`)}</li>
		{/each}
	</ul>
</PhotoBanner>

<WhyUs />
<PhotoStrip ids={['payment', 'airport', 'passport']} />
<HowItWorks />
<SectorsSection />
<ApiSection />
<SecuritySection />
<PricingSection />
<FinalCta />

<style lang="scss">
	.checks { display: grid; gap: 0.6rem; justify-items: start; }
	li { display: inline-flex; align-items: center; gap: 0.55rem; padding: 0.55rem 1rem; border-radius: var(--radius-pill); background: rgb(255 255 255 / 0.92); color: #0b2447; border: 1px solid rgb(11 36 71 / 0.1); font-size: var(--fs-sm); font-weight: 700; box-shadow: 0 10px 24px -14px rgb(7 24 47 / 0.5); opacity: 0; transform: translateX(-12px); animation: pop 0.6s var(--ease) var(--d) forwards; :global(svg) { color: var(--accent-mint); } &.final { background: var(--accent-mint); color: #032a1d; border-color: transparent; :global(svg) { color: #032a1d; } } }
	@keyframes pop { to { opacity: 1; transform: none; } }
	@media (prefers-reduced-motion: reduce) { li { opacity: 1; transform: none; animation: none; } }
</style>
