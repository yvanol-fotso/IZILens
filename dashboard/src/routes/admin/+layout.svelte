<script lang="ts">
	import type { Snippet } from 'svelte';
	import { ArrowLeft } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';

	let { children }: { children: Snippet } = $props();
	const i18n = getI18n();
</script>

<svelte:head><title>Kafintech · IZI LENS</title><meta name="robots" content="noindex, nofollow" /></svelte:head>

<main id="main">
	<a href="/app/admin"><ArrowLeft size={16} />{i18n.locale === 'en' ? 'Back to administration' : 'Retour à l’administration'}</a>
	{@render children()}
</main>

<style lang="scss">
	main { padding: 2rem clamp(1rem, 3vw, 2.5rem) 4rem; width: min(100%, 900px); margin-inline: auto; display: grid; gap: 1rem; }
	a { display: inline-flex; gap: 0.4rem; align-items: center; font-weight: 700; font-size: var(--fs-sm); width: fit-content; }
</style>
