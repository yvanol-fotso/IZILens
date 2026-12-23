<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { PricingExplorer } from '$lib/components/marketing';
	import { Card, Button, PageHero } from '$lib/components/shared';
	import { quoteHref } from '$lib/config/services';

	let { data } = $props();
	const i18n = getI18n();
	const { t } = i18n;
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).rates);
</script>

<svelte:head>
	<title>{c.heroKicker} | IZI LENS</title>
	<meta name="description" content={c.heroText} />
</svelte:head>

<PageHero kicker={c.heroKicker} title={c.heroTitle}>
	<p>{c.heroText}</p>
	<p>✓ {c.heroPoints.join('   ✓ ')}</p>
</PageHero>

<div class="container marketing-pricing">
	<PricingExplorer data={data.pricing} />

	<div class="narrow">
		<Card title={t('marketing.pricing.faq')}>
			<p class="muted">{t('marketing.pricing.faqBilling')}</p>
			<p class="muted">{t('marketing.pricing.faqTaxes')}</p>
		</Card>
	</div>

	<div class="narrow">
		<Card>
			<div class="cta-content">
				<div>
					<h3>{t('marketing.pricing.ctaTitle')}</h3>
					<p class="muted">{t('marketing.pricing.ctaText')}</p>
				</div>
				<div class="cta-actions">
					<Button href="/register" variant="brand">{t('marketing.pricing.start')}</Button>
					<Button href={quoteHref()} variant="outline">{t('marketing.pricing.contact')}</Button>
				</div>
			</div>
		</Card>
	</div>
</div>

<style lang="scss">
	.marketing-pricing { padding: 2.5rem 0 4rem; }
	.narrow { margin: 2rem auto 0; max-width: 800px; }
	.cta-content { display: flex; justify-content: space-between; align-items: center; gap: 2rem; flex-wrap: wrap; }
	.cta-content h3 { margin: 0 0 0.5rem 0; font-size: var(--fs-xl); }
	.cta-actions { display: flex; gap: 1rem; flex-wrap: wrap; }
	.muted { color: var(--fg-muted); font-size: var(--fs-sm); line-height: 1.6; margin-bottom: 1rem; }
</style>
