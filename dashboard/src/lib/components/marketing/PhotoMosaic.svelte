<script lang="ts">
	import { reveal } from '$lib/actions/reveal';
	import Photo from './Photo.svelte';
	import type { PhotoId } from './photos';

	/** Mosaïque « bento » : 1 grande photo + 4 petites (5 identifiants attendus). */
	let { ids, bg = 'transparent', pad = '3.5rem' }: { ids: PhotoId[]; bg?: string; pad?: string } = $props();
</script>

<section class="band" style:background={bg} style:padding-block={pad}>
	<div class="container mosaic">
		{#each ids.slice(0, 5) as id, i (id)}
			<div class="m m{i}" use:reveal={{ delay: i * 90 }}><Photo {id} ratio="auto" fx={i === 0 ? 'zoom' : 'none'} shadow /></div>
		{/each}
	</div>
</section>

<style lang="scss">
	.mosaic { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); grid-template-rows: repeat(2, 200px); gap: 1rem; }
	.m { min-height: 0; :global(.photo) { height: 100%; aspect-ratio: auto !important; } }
	.m0 { grid-column: span 2; grid-row: span 2; }
	@media (max-width: 760px) { .mosaic { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: none; grid-auto-rows: 160px; } .m0 { grid-column: span 2; grid-row: span 1; } }
</style>
