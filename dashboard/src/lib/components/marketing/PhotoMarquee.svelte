<script lang="ts">
	import Photo from './Photo.svelte';
	import type { PhotoId } from './photos';

	/** Bande de photos qui défile en continu (pause au survol, fixe si « réduire les animations »). */
	let { ids, height = 220, speed = 46, bg = 'transparent', pad = '3rem' }: { ids: PhotoId[]; height?: number; speed?: number; bg?: string; pad?: string } = $props();
</script>

<section class="marquee" style:background={bg} style:padding-block={pad} style:--h="{height}px" style:--dur="{speed}s">
	<div class="track">
		{#each [0, 1] as copy (copy)}
			<div class="set" aria-hidden={copy === 1}>
				{#each ids as id (id)}
					<div class="item"><Photo {id} ratio="3/2" loading="lazy" /></div>
				{/each}
			</div>
		{/each}
	</div>
</section>

<style lang="scss">
	.marquee { overflow: hidden; mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent); }
	.track { display: flex; width: max-content; animation: slide var(--dur) linear infinite; &:hover { animation-play-state: paused; } }
	.set { display: flex; gap: 1.1rem; padding-right: 1.1rem; }
	.item { height: var(--h); aspect-ratio: 3 / 2; flex: none; :global(.photo) { height: 100%; box-shadow: var(--shadow-sm, 0 6px 18px -10px rgb(7 24 47 / 0.35)); } }
	@keyframes slide { to { transform: translateX(-50%); } }
	@media (max-width: 640px) { .item { height: calc(var(--h) * 0.72); } }
	@media (prefers-reduced-motion: reduce) { .marquee { overflow-x: auto; mask-image: none; } .track { animation: none; } .set[aria-hidden='true'] { display: none; } }
</style>
