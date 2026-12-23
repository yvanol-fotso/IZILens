<script lang="ts">
	import { PARTNERS } from '$lib/config/partners';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { SectionHeader } from '$lib/components/shared';

	/** `compact` : bande des partenaires principaux sous l'image d'accueil. */
	let { compact = false }: { compact?: boolean } = $props();
	const { t } = getI18n();
	const items = $derived(compact ? PARTNERS.filter((p) => p.home) : PARTNERS);
</script>

<section id="partners" class="s" class:compact aria-label={t('mk.partners.title')}>
	<div class="container">
		{#if compact}<p class="label">{t('mk.partners.title')}</p>
		{:else}<SectionHeader title={t('mk.partners.title')}><p>{t('mk.partners.text')}</p></SectionHeader>{/if}
		<ul>
			{#each items as p (p.name)}
				<li>
					<svelte:element this={p.url ? 'a' : 'span'} href={p.url} target={p.url ? '_blank' : undefined} rel={p.url ? 'noopener noreferrer' : undefined}>
						{#if p.logo}<img src={p.logo} alt={p.name} />{:else}<b>{p.name}</b>{/if}
					</svelte:element>
				</li>
			{/each}
		</ul>
	</div>
</section>

<style lang="scss">
	.s { padding: 5rem 0; background: var(--bg-soft); border-block: 1px solid var(--border); }
	.compact { padding: 1.6rem 0; }
	.label { text-align: center; font-weight: 700; font-size: var(--fs-sm); color: var(--fg-muted); margin-bottom: 1rem; }
	ul { display: flex; flex-wrap: wrap; justify-content: center; gap: 1rem; }
	/* Fond blanc fixe : les logos restent lisibles en thème sombre. */
	li { display: grid; place-items: center; width: 210px; height: 140px; padding: 1.1rem; background: #fff; border: 1px solid var(--border); border-radius: var(--radius-lg); }
	.compact li { height: 96px; padding: 0.7rem 1rem; }
	span, a { display: contents; }
	img { max-width: 100%; max-height: 100px; object-fit: contain; }
	.compact img { max-height: 72px; }
	b { color: #071b35; font-size: var(--fs-lg); }
	@media (max-width: 600px) { li, .compact li { width: calc(50% - 0.5rem); height: 90px; } img, .compact img { max-height: 62px; } }
</style>
