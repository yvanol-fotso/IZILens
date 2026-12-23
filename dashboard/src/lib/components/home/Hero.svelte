<script lang="ts">
	import { ArrowRight, ScanFace, FileCheck2, ShieldCheck, Fingerprint } from '@lucide/svelte';
	import { signupHref } from '$lib/config/services';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { Button } from '$lib/components/shared';
	const { t } = getI18n();
	/** Image de fond : remplacer le fichier static/marketing/home/hero-bg.webp pour la changer. */
	const background = '/marketing/home/hero-bg.webp';
</script>

<section class="hero">
	<img class="bg" src={background} alt="" fetchpriority="high" />
	<div class="container">
		<div class="copy">
			<p class="slogan">{t('site.slogan')}</p>
			<h1>{t('home.hero.title')}</h1>
			<p class="sub">{t('home.hero.text1')}</p>
			<p class="sub">{t('home.hero.text2')}</p>
			<div class="ctas">
				<Button href={signupHref} size="lg">{t('home.hero.primary')}{#snippet iconAfter()}<ArrowRight size={18} />{/snippet}</Button>
				<Button href="/services" size="lg" variant="outline" class="ghost-light">{t('home.hero.secondary')}</Button>
			</div>
			<ul class="chips" aria-hidden="true">
				<li><FileCheck2 size={16} />{t('home.hero.demoDocument')}</li>
				<li><Fingerprint size={16} />{t('home.hero.demoFace')}</li>
				<li><ScanFace size={16} />{t('home.hero.demoLiveness')}</li>
				<li class="final"><ShieldCheck size={16} />{t('home.hero.demoRisk')}</li>
			</ul>
		</div>
	</div>
</section>

<style lang="scss">
	.hero { position: relative; overflow: hidden; isolation: isolate; background: var(--brand-navy); color: #fff; padding: calc(var(--header-h) + 4.5rem) 0 5rem; }
	.bg { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 75% 30%; z-index: -2; }
	.hero::after { content: ''; position: absolute; inset: 0; z-index: -1; background: linear-gradient(90deg, rgb(7 27 53 / 0.96) 0%, rgb(7 27 53 / 0.86) 42%, rgb(7 27 53 / 0.15) 75%); }
	.copy { max-width: 640px; }
	.slogan { color: var(--brand-cyan); font-style: italic; font-weight: 700; font-size: var(--fs-sm); margin-bottom: 1.1rem; }
	h1 { font-size: clamp(2.3rem, 1.5rem + 3.6vw, 4.2rem); letter-spacing: -0.04em; line-height: 1.04; max-width: 17ch; }
	.sub { margin-top: 1.2rem; font-size: var(--fs-lg); color: #d0def0; max-width: 54ch; line-height: 1.65; }
	.ctas { margin-top: 2.2rem; display: flex; gap: 0.8rem; flex-wrap: wrap; :global(.ghost-light) { color: #fff; border-color: rgb(255 255 255 / 0.4); &:hover { border-color: var(--brand-cyan) !important; color: var(--brand-cyan) !important; } } }
	.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1.8rem; li { display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.45rem 0.85rem; border-radius: var(--radius-pill); background: rgb(7 27 53 / 0.6); border: 1px solid rgb(255 255 255 / 0.18); font-size: var(--fs-sm); font-weight: 700; :global(svg) { color: var(--accent-mint); } &.final { background: var(--accent-mint); color: #032a1d; border-color: transparent; :global(svg) { color: #032a1d; } } } }
	@media (max-width: 900px) { .hero::after { background: rgb(7 27 53 / 0.82); } .hero { padding-bottom: 3.5rem; } }
</style>
