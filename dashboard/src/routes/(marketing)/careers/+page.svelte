<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { JOB_OFFERS } from '$lib/config/careers';
	import { SITE } from '$lib/config/site';
	import { photoSrc, type PhotoId } from '$lib/components/marketing/photos';
	import { Button } from '$lib/components/shared';

	const i18n = getI18n();
	const c = $derived((i18n.locale === 'en' ? mkEn : mkFr).careers);
	const mail = (title?: string) => `mailto:${SITE.email}?subject=${encodeURIComponent(title ? `${c.subject} : ${title}` : c.subject)}`;
	const sides: PhotoId[][] = [['business', 'developer'], ['airport', 'night']];
</script>

<svelte:head><title>{c.title} · IZI LENS</title><meta name="description" content={c.subtitle} /></svelte:head>

<section class="join">
	<div class="container wrap">
		<div class="pics" aria-hidden="true">{#each sides[0] as id (id)}<img src={photoSrc(id)} alt="" />{/each}</div>
		<div class="mid">
			<p class="kicker">{c.title}</p>
			<h1>{c.heroTitle}</h1>
			<p>{c.subtitle}</p>
			<Button href="#offers" variant="brand" size="lg">{c.join}</Button>
		</div>
		<div class="pics right" aria-hidden="true">{#each sides[1] as id (id)}<img src={photoSrc(id)} alt="" />{/each}</div>
	</div>
</section>

<div class="container body">
	<section>
		<h2>{c.whyTitle}</h2>
		<div class="grid">{#each c.why as w (w.title)}<article><h3>{w.title}</h3><p>{w.text}</p></article>{/each}</div>
	</section>
	<section id="offers">
		<h2>{c.openTitle}</h2>
		{#each JOB_OFFERS as job (job.title.fr)}
			<article class="job">
				<div><h3>{job.title[i18n.locale]}</h3><p>{job.location} · {job.type}</p></div>
				<Button href={mail(job.title[i18n.locale])} variant="brand">{c.apply}</Button>
			</article>
		{:else}
			<p class="muted">{c.none}</p>
		{/each}
		<div class="cta"><Button href={mail()} variant="outline">{c.spontaneous}</Button></div>
	</section>
</div>

<style lang="scss">
	.join { padding: calc(var(--header-h) + 3rem) 0 3rem; background: var(--surface); border-bottom: 1px solid var(--border); }
	.wrap { display: grid; grid-template-columns: 1fr 1.6fr 1fr; gap: 2rem; align-items: center; }
	.mid { display: grid; gap: 1rem; justify-items: center; text-align: center; h1 { font-size: var(--fs-3xl); } p { color: var(--fg-muted); } .kicker { color: var(--primary); font-weight: 800; } }
	.pics { display: grid; gap: 1rem; img { width: 80%; aspect-ratio: 4/3; object-fit: cover; border-radius: var(--radius-lg); box-shadow: var(--shadow-md); transform: rotate(-4deg); } img:last-child { justify-self: end; transform: rotate(5deg); } }
	.body { padding: 3.5rem 0 5rem; display: grid; gap: 3rem; }
	section[id] { scroll-margin-top: calc(var(--header-h) + 16px); }
	h2 { font-size: var(--fs-2xl); margin-bottom: 1.2rem; }
	.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; }
	article { padding: 1.5rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); p { color: var(--fg-muted); font-size: var(--fs-sm); margin-top: 0.3rem; } }
	.job { display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; margin-bottom: 0.8rem; }
	.muted { color: var(--fg-muted); } .cta { margin-top: 1.2rem; }
	@media (max-width: 800px) { .wrap { grid-template-columns: 1fr; } .pics { display: none; } }
</style>
