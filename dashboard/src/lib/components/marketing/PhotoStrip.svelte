<script lang="ts">
	import { reveal } from '$lib/actions/reveal';
	import Photo from './Photo.svelte';
	import type { PhotoId } from './photos';

	/** Bandeau de 2 à 4 photos, décalées verticalement, qui apparaissent l'une après l'autre. */
	let { ids, bg = 'transparent', pad = '3.5rem' }: { ids: PhotoId[]; bg?: string; pad?: string } = $props();
	const ratios = ['4/5', '4/3', '4/5', '4/3'];
</script>

<section class="band" style:background={bg} style:padding-block={pad}>
	<div class="container grid" style:--n={ids.length}>
		{#each ids as id, i (id)}
			<div class="cell" class:low={i % 2 === 1} use:reveal={{ delay: i * 120 }}>
				<Photo {id} ratio={ratios[i % ratios.length]} fx="zoom" delay={i * 1.5} shadow />
			</div>
		{/each}
	</div>
</section>

<style lang="scss">
	.grid { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 1.2rem; align-items: start; }
	.cell.low { margin-top: 2.2rem; }
	@media (max-width: 760px) { .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .cell.low { margin-top: 1.2rem; } .cell:nth-child(n + 5) { display: none; } }
</style>
