<script lang="ts">
	import { Search } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { Input, PageHero } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).faq);
	let query = $state('');
	const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
	const groups = $derived(
		data.groups
			.map((g) => ({ ...g, items: g.items.filter((f) => norm(`${f.q} ${f.a}`).includes(norm(query.trim()))) }))
			.filter((g) => g.items.length)
	);
</script>

<svelte:head><title>{c.title} · IZI LENS</title><meta name="description" content={c.subtitle} /></svelte:head>

<PageHero title={c.title}><p>{c.subtitle}</p></PageHero>

<div class="container body">
	<Input label={c.search} name="q" type="search" icon={Search} bind:value={query} />
	{#each groups as g (g.title)}
		<section>
			{#if g.title}<h2>{g.title}</h2>{/if}
			{#each g.items as f, i (i)}<details><summary>{f.q}</summary><div class="answer">{@html f.html}</div></details>{/each}
		</section>
	{:else}<p class="muted">{c.empty}</p>{/each}
	<p class="muted">{c.more} <a href="/contact#form">{c.moreCta}</a></p>
</div>

<style lang="scss">
	.body { max-width: 860px; padding: 3rem 0 5rem; display: grid; gap: 2rem; }
	section { display: grid; gap: 0.6rem; } h2 { font-size: var(--fs-xl); }
	details { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 1rem 1.2rem; } summary { font-weight: 700; cursor: pointer; } .answer, .muted { margin-top: 0.6rem; color: var(--fg-muted); }
	.answer :global(p + p), .answer :global(ul), .answer :global(ol) { margin-top: 0.6rem; } .answer :global(ul), .answer :global(ol) { padding-left: 1.2rem; }
</style>
