<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { signupHref } from '$lib/config/services';
	import { BulletList, Button, CtaBand, PageHero } from '$lib/components/shared';

	const i18n = getI18n();
	const { t } = i18n;
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).how);
</script>

<svelte:head><title>{c.title} · IZI LENS</title><meta name="description" content={c.subtitle} /></svelte:head>

<PageHero title={c.title}><p>{c.subtitle}</p></PageHero>

<div class="container body">
	<nav aria-label={c.title}>
		{#each c.steps as s, i (i)}<a href="#step-{i + 1}"><span>{i + 1}</span>{s.title}</a>{/each}
	</nav>
	<ol>
		{#each c.steps as s, i (i)}
			<li id="step-{i + 1}">
				<p class="n">{c.stepLabel} {i + 1}</p>
				<h2>{s.title}</h2>
				<p class="lead">{s.text}</p>
				<h3>{c.tips}</h3>
				<BulletList items={s.points} />
			</li>
		{/each}
	</ol>
</div>

<CtaBand title={c.ctaTitle}>
	{#snippet actions()}
		<Button href={signupHref} size="lg">{t('common.demo')}</Button>
		<Button href="/developers" size="lg" variant="outline" class="ghost-light">{c.ctaDocs}</Button>
	{/snippet}
</CtaBand>

<style lang="scss">
	.body { display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 3rem; align-items: start; padding: 3.5rem 0 4.5rem; }
	nav { position: sticky; top: calc(var(--header-h) + 16px); display: grid; gap: 0.3rem; a { display: flex; gap: 0.6rem; align-items: center; padding: 0.55rem 0.7rem; border-radius: var(--radius-sm); color: var(--fg); font-weight: 700; font-size: var(--fs-sm); &:hover { background: var(--surface-2); text-decoration: none; } } span { width: 26px; height: 26px; flex-shrink: 0; display: grid; place-items: center; border-radius: 50%; background: var(--brand-navy); color: var(--brand-cyan); } }
	ol { display: grid; gap: 1.2rem; }
	li { scroll-margin-top: calc(var(--header-h) + 16px); padding: 1.8rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); }
	.n { color: var(--primary); font-weight: 800; font-size: var(--fs-sm); } h2 { font-size: var(--fs-2xl); } .lead { color: var(--fg-muted); margin: 0.6rem 0 1.2rem; max-width: 70ch; } h3 { font-size: var(--fs-md); margin-bottom: 0.6rem; }
	@media (max-width: 860px) { .body { grid-template-columns: 1fr; gap: 1.5rem; } nav { position: static; } }
</style>
