<script lang="ts">
	import { enhance } from '$app/forms';
	import { goto } from '$app/navigation';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { toastSuccess } from '$lib/stores/toast';
	import { Badge, Button, Card, FormAlert, Input, PageHeader, Table, Textarea } from '$lib/components/shared';
	import type { SubmitFunction } from '@sveltejs/kit';

	let { data, form } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);

	let title = $state('');
	let body = $state('');
	let category = $state('');
	let position = $state('');
	let published = $state(true);
	let loading = $state(false);
	$effect(() => {
		const c = data.current;
		title = c?.title ?? '';
		body = c?.body ?? '';
		category = c?.category ?? '';
		position = String(c?.position ?? (Math.max(0, ...data.items.map((i) => i.position)) + 10));
		published = c ? c.status === 'published' : true;
	});
	const categories = $derived([...new Set(data.items.map((i) => i.category).filter(Boolean))]);

	const submit: SubmitFunction = () => {
		loading = true;
		return async ({ result, update }) => {
			loading = false;
			if (result.type !== 'success') return update({ reset: false });
			toastSuccess(L('Enregistré', 'Saved'));
			await update({ reset: false });
			title = body = '';
			await goto(`?locale=${data.locale}`, { invalidateAll: true, noScroll: true });
		};
	};
	const confirmDelete: SubmitFunction = (input) => {
		if (!confirm(L('Supprimer définitivement cette question ?', 'Permanently delete this question?'))) return input.cancel();
		return submit(input);
	};
</script>

<svelte:head><title>FAQ · Kafintech</title></svelte:head>
<PageHeader title="FAQ" subtitle={L('Questions affichées sur la page publique /faq. Les réponses acceptent le Markdown.', 'Questions shown on the public /faq page. Answers accept Markdown.')} />

<div class="tabs">{#each ['fr', 'en'] as l (l)}<a class:on={data.locale === l} href="?locale={l}">{l.toUpperCase()}</a>{/each}</div>

<FormAlert {form} />

{#if !data.items.length}
	<Card title={L(`Le site affiche les ${data.builtinCount} questions d’origine`, `The site shows the ${data.builtinCount} original questions`)} description={L('Importez-les pour pouvoir les modifier. Elles restent identiques sur le site.', 'Import them to edit them. The site stays the same.')}>
		<form method="POST" action="?/import" use:enhance={submit}><input type="hidden" name="locale" value={data.locale} /><Button type="submit" variant="brand" {loading}>{L('Importer les questions du site', 'Import the site questions')}</Button></form>
	</Card>
{/if}

<div class="grid">
	<Card title={L('Questions', 'Questions')} padded={false}>
		<Table caption="FAQ">
			<thead><tr><th>{L('Ordre', 'Order')}</th><th>{L('Question', 'Question')}</th><th>{L('Rubrique', 'Section')}</th><th>{L('Statut', 'Status')}</th><th></th></tr></thead>
			<tbody>
				{#each data.items as q (q.id)}
					<tr>
						<td>{q.position}</td>
						<td>{q.title}</td>
						<td>{q.category || '—'}</td>
						<td><Badge tone={q.status === 'published' ? 'success' : 'neutral'}>{q.status === 'published' ? L('Publiée', 'Published') : L('Masquée', 'Hidden')}</Badge></td>
						<td><div class="act">
							<a class="cell-link" href="?locale={data.locale}&id={q.id}">{L('Modifier', 'Edit')}</a>
							<form method="POST" action="?/delete" use:enhance={confirmDelete}><input type="hidden" name="id" value={q.id} /><button class="cell-link" type="submit">{L('Supprimer', 'Delete')}</button></form>
						</div></td>
					</tr>
				{:else}
					<tr><td colspan="5" class="muted">{L('Aucune question enregistrée.', 'No saved question.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>

	<Card title={data.current ? L('Modifier la question', 'Edit question') : L('Nouvelle question', 'New question')}>
		<form method="POST" action="?/save" class="stack" use:enhance={submit}>
			<input type="hidden" name="locale" value={data.locale} />
			<input type="hidden" name="id" value={data.current?.id ?? ''} />
			<Input label={L('Question', 'Question')} name="title" bind:value={title} maxlength={200} required />
			<Textarea label={L('Réponse (Markdown)', 'Answer (Markdown)')} name="body" bind:value={body} rows={9} required />
			<Input label={L('Rubrique', 'Section')} name="category" bind:value={category} maxlength={60} list="faq-categories" />
			<datalist id="faq-categories">{#each categories as c (c)}<option value={c}></option>{/each}</datalist>
			<Input label={L('Ordre d’affichage', 'Display order')} name="position" type="number" min="0" bind:value={position} />
			<label class="check"><input type="checkbox" name="published" bind:checked={published} /> {L('Visible sur le site', 'Visible on the site')}</label>
			<div class="buttons">
				<Button type="submit" variant="brand" {loading}>{L('Enregistrer', 'Save')}</Button>
				{#if data.current}<Button href="?locale={data.locale}" variant="ghost">{L('Annuler', 'Cancel')}</Button>{/if}
			</div>
		</form>
	</Card>
</div>

<style lang="scss">
	.tabs { display: flex; gap: 0.4rem; margin-bottom: 1rem; a { padding: 0.45rem 0.9rem; border-radius: var(--radius-pill); border: 1px solid var(--border-strong); font-size: var(--fs-sm); font-weight: 700; color: var(--fg-muted); text-decoration: none; &.on { background: var(--primary); border-color: var(--primary); color: var(--primary-fg); } } }
	.grid { display: grid; grid-template-columns: minmax(0, 1fr) 420px; gap: 1.25rem; align-items: start; margin-top: 1rem; @media (max-width: 1100px) { grid-template-columns: 1fr; } }
	.act { display: flex; gap: 0.7rem; button { background: none; border: 0; cursor: pointer; padding: 0; } }
	.check { display: flex; gap: 0.5rem; align-items: center; font-size: var(--fs-sm); font-weight: 700; }
	.buttons { display: flex; gap: 0.6rem; }
</style>
