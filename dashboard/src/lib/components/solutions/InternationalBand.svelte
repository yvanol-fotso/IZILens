<script lang="ts">
	import { Globe2 } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { Button } from '$lib/components/shared';
	import { Photo } from '$lib/components/marketing';
	const { t } = getI18n();
</script>

<section class="s">
	<div class="container wrap">
		<div class="visual">
			<Photo id="airport" ratio="4/5" fx="zoom" shadow />
			<div class="globe" aria-hidden="true"><Globe2 size={64} strokeWidth={1.2} /></div>
		</div>
		<div>
			<p class="kick">{t('sol.intl.kicker')}</p>
			<h2>{t('sol.intl.title')}</h2>
			<p>{t('sol.intl.p1')}</p><p>{t('sol.intl.p2')}</p><p>{t('sol.intl.p3')}</p>
			<div class="row"><Button href="/services">{t('sol.intl.primary')}</Button><Button href="/contact#form" variant="outline" class="ghost-light">{t('sol.intl.secondary')}</Button></div>
		</div>
	</div>
</section>

<style lang="scss">
	.s { padding: 5.5rem 0; background: var(--brand-navy); color: #fff; } .wrap { display: grid; grid-template-columns: 0.8fr 1.2fr; gap: 3.5rem; align-items: center; }
	.visual { position: relative; max-width: 360px; :global(.photo) { border: 1px solid rgb(255 255 255 / 0.18); } }
	.globe { position: absolute; right: -1.2rem; bottom: -1.2rem; width: 104px; aspect-ratio: 1; border-radius: 50%; background-color: var(--brand-navy); display: grid; place-items: center; color: var(--brand-cyan); background: radial-gradient(circle at 30% 30%, rgb(34 199 242 / 0.25), transparent 70%); border: 1px solid rgb(255 255 255 / 0.15); }
	.kick { color: var(--brand-cyan); font-style: italic; font-weight: 700; font-size: var(--fs-sm); } h2 { font-size: var(--fs-3xl); margin: 0.6rem 0 1rem; } p { color: #a9bfdc; margin-bottom: 0.8rem; } .row { margin-top: 1.4rem; :global(.ghost-light) { color: #fff; border-color: rgb(255 255 255 / 0.3); } }
	@media (max-width: 900px) { .wrap { grid-template-columns: 1fr; } .visual { max-width: 280px; } }
</style>
