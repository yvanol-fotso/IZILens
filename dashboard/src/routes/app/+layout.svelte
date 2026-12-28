<script lang="ts">
	import type { Snippet } from 'svelte';
	import { Sidebar, Topbar } from '$lib/components/layout';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { afterNavigate, goto } from '$app/navigation';
	import { page } from '$app/state';
	import { faceToast } from '$lib/components/liveness/faceToast';

	let { data, children }: { data: { user: import('$lib/types').SessionUser; pending?: number }; children: Snippet } = $props();
	const i18n = getI18n();
	const { t } = i18n;

	// Retour d'une vérification faciale (?face=passed|review|failed) : confirmation, puis nettoyage de l'adresse.
	afterNavigate(() => {
		const status = page.url.searchParams.get('face');
		if (!status) return;
		faceToast(status, i18n.locale, page.url.pathname);
		const url = new URL(page.url);
		url.searchParams.delete('face');
		void goto(url.pathname + url.search, { replaceState: true, keepFocus: true, noScroll: true });
	});
</script>

<svelte:head><title>{t('meta.app')} · IZI LENS</title><meta name="robots" content="noindex" /></svelte:head>

<div class="app">
	<Sidebar user={data.user} />
	<div class="col">
		<Topbar user={data.user} pending={data.pending ?? 0} />
		<main id="main">{@render children()}</main>
	</div>
</div>

<style lang="scss">
	.app { display: flex; min-height: 100dvh; }
	.col { flex: 1; min-width: 0; display: flex; flex-direction: column; }
	main { padding: 2rem clamp(1rem, 3vw, 2.5rem) 4rem; width: min(100%, 1280px); margin-inline: auto; flex: 1; }
</style>
