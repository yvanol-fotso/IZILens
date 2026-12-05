<script lang="ts">
	import type { Snippet } from 'svelte';
	import { reveal } from '$lib/actions/reveal';
	import Photo from './Photo.svelte';
	import type { PhotoId } from './photos';

	/** Grande bannière panoramique ; `scan` ajoute un balayage lumineux (effet de reconnaissance faciale). */
	let { id, ratio = '21/9', scan = false, bg = 'transparent', pad = '3.5rem', children }: { id: PhotoId; ratio?: string; scan?: boolean; bg?: string; pad?: string; children?: Snippet } = $props();
</script>

<section class="band" style:background={bg} style:padding-block={pad}>
	<div class="container">
		<div class="frame" use:reveal>
			<Photo {id} {ratio} shadow />
			{#if scan}<span class="beam" aria-hidden="true"></span>{/if}
			{#if children}<div class="over">{@render children()}</div>{/if}
		</div>
	</div>
</section>

<style lang="scss">
	.frame { position: relative; border-radius: var(--radius-xl); overflow: hidden; --img-radius: var(--radius-xl); }
	.beam { position: absolute; top: 0; bottom: 0; width: 90px; left: -90px; pointer-events: none; background: linear-gradient(90deg, transparent, rgb(34 199 242 / 0.32), transparent); border-right: 2px solid rgb(34 199 242 / 0.8); animation: sweep 5.5s ease-in-out infinite; }
	.over { position: absolute; inset: 0; display: flex; align-items: center; padding: clamp(1rem, 4vw, 3.5rem); max-width: 52%; }
	@keyframes sweep { 0% { left: -90px; opacity: 0; } 12% { opacity: 1; } 88% { opacity: 1; } 100% { left: 100%; opacity: 0; } }
	@media (max-width: 700px) { .over { position: static; max-width: none; padding: 1rem; } .frame :global(.photo) { aspect-ratio: 16 / 9 !important; } }
	@media (prefers-reduced-motion: reduce) { .beam { display: none; } }
</style>
