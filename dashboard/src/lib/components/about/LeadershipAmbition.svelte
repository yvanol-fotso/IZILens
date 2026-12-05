<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { BulletList, SectionHeader } from '$lib/components/shared';
	import { Photo } from '$lib/components/marketing';
	const { t, list } = getI18n();
</script>

<section class="lead">
	<div class="container wrap">
		<div>
			<SectionHeader title={t('about.leadership.title')} kicker={t('about.leadership.kicker')}><p>{t('about.leadership.text')}</p></SectionHeader>
			<p class="intro">{t('about.leadership.intro')}</p>
			<BulletList items={list('about.leadership.roles')} />
			<p class="note">{t('about.leadership.note')}</p>
		</div>
		<div class="pics">
			<Photo id="airport" ratio="4/3" fx="zoom" shadow />
			<div class="sub"><Photo id="scanId" ratio="4/3" fx="float" shadow /></div>
		</div>
	</div>
</section>

<section class="amb">
	<div class="container">
		<p class="kick">{t('about.ambition.kicker')}</p>
		<h2>{t('about.ambition.title')}</h2>
		<p>{t('about.ambition.p1')}</p><p>{t('about.ambition.p2')}</p>
	</div>
</section>

<style lang="scss">
	.lead { padding: 5.5rem 0; background: var(--bg); } .wrap { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr); gap: 3.5rem; align-items: center; } .pics { display: grid; gap: 1.2rem; } .sub { width: 72%; justify-self: end; margin-top: -3.5rem; border: 4px solid var(--bg); border-radius: var(--radius-lg); } .intro { font-weight: 700; margin-bottom: 1rem; } .note { margin-top: 1.4rem; padding: 1rem 1.2rem; background: var(--info-bg); color: var(--info); border-radius: var(--radius); font-size: var(--fs-sm); font-weight: 600; max-width: 62ch; }
	.amb { padding: 5.5rem 0; background: var(--brand-navy); color: #fff; text-align: center; background-image: radial-gradient(50% 90% at 50% 100%, rgb(0 143 203 / 0.35), transparent 70%); .container { max-width: 780px; } .kick { color: var(--brand-cyan); font-style: italic; font-weight: 700; font-size: var(--fs-sm); } h2 { font-size: var(--fs-3xl); margin: 0.7rem 0 1.4rem; } p { color: #a9bfdc; font-size: var(--fs-lg); margin-bottom: 1rem; } }
	@media (max-width: 900px) { .wrap { grid-template-columns: 1fr; gap: 2.5rem; } .sub { margin-top: -2rem; } }
</style>
