<script lang="ts">
	import { ImageOff } from '@lucide/svelte';
	import { PHOTOS, photoSrc, type PhotoId } from './photos';
	import { getI18n } from '$lib/i18n/index.svelte';

	interface Props {
		id: PhotoId;
		/** ex: "16/10". Par défaut : ratio naturel de la photo. */
		ratio?: string;
		fit?: 'cover' | 'contain';
		/** Surcharge du cadrage (object-position). */
		pos?: string;
		loading?: 'lazy' | 'eager';
		/** Animation : float = flottement, zoom = lent zoom « Ken Burns », none = fixe. */
		fx?: 'none' | 'float' | 'zoom';
		/** Délai d'animation (s), pour désynchroniser plusieurs photos. */
		delay?: number;
		rounded?: boolean;
		shadow?: boolean;
		alt?: string;
	}
	let { id, ratio, fit = 'cover', pos, loading = 'lazy', fx = 'none', delay = 0, rounded = true, shadow = false, alt }: Props = $props();

	const { t } = getI18n();
	const def = $derived(PHOTOS[id]);
	let failed = $state(false);
</script>

<figure class="photo fx-{fx}" class:rounded class:shadow style:aspect-ratio={ratio ?? `${def.w}/${def.h}`} style:--delay="{delay}s">
	{#if failed}
		<div class="ph" role="img" aria-label={alt ?? t(`photos.alt.${id}`)}><ImageOff size={30} /></div>
	{:else}
		<img src={photoSrc(id)} alt={alt ?? t(`photos.alt.${id}`)} width={def.w} height={def.h} {loading} decoding="async" style:object-fit={fit} style:object-position={pos ?? def.pos} onerror={() => (failed = true)} />
	{/if}
</figure>

<style lang="scss">
	.photo { position: relative; width: 100%; margin: 0; overflow: hidden; background: var(--bg-soft); &.rounded { border-radius: var(--img-radius, var(--radius-lg)); } &.shadow { box-shadow: var(--shadow-md); } }
	img { display: block; width: 100%; height: 100%; transition: transform 0.9s var(--ease); }
	.photo:hover img { transform: scale(1.04); }
	.ph { position: absolute; inset: 0; display: grid; place-items: center; color: var(--fg-muted); background: repeating-linear-gradient(135deg, var(--bg-soft) 0 12px, var(--surface) 12px 24px); }
	.fx-zoom img { animation: kenburns 22s ease-in-out var(--delay) infinite alternate; }
	.fx-zoom:hover img { animation-play-state: paused; }
	.fx-float { animation: bob 6s ease-in-out var(--delay) infinite; }
	@keyframes kenburns { from { transform: scale(1); } to { transform: scale(1.1) translate(-1.5%, -1%); } }
	@keyframes bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
	@media (prefers-reduced-motion: reduce) { .fx-zoom img, .fx-float { animation: none; } .photo:hover img { transform: none; } }
</style>
