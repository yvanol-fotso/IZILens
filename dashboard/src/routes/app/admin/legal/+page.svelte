<script lang="ts">
	import { enhance } from '$app/forms';
	import { goto, invalidateAll } from '$app/navigation';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { toastSuccess } from '$lib/stores/toast';
	import { formatDate } from '$lib/utils/format';
	import { Badge, Button, Card, FormAlert, Input, PageHeader, Table, Textarea } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const kinds = [['terms', L('Conditions d’utilisation', 'Terms of use')], ['privacy', L('Confidentialité', 'Privacy')], ['cookies', 'Cookies']] as const;
	let title = $state(data.start.title);
	let body = $state(data.start.body);
	let label = $state(data.start.label);
	$effect(() => { title = data.start.title; body = data.start.body; label = data.start.label; });
</script>

<svelte:head><title>{L('Documents légaux', 'Legal documents')} · Kafintech</title></svelte:head>
<PageHeader title={L('Documents légaux', 'Legal documents')} subtitle={L('Avant chaque modification, la version précédente est sauvegardée dans l’historique et peut être republiée. Le site public affiche la version en vigueur. Format : Markdown (## pour les sections).', 'Before each change, the previous version is saved in the history and can be republished. The public site shows the current version. Format: Markdown (## for sections).')} />

<div class="tabs">
	{#each kinds as [k, name] (k)}<a class:on={data.kind === k} href="?kind={k}&locale={data.locale}">{name}</a>{/each}
	<span class="sep"></span>
	{#each ['fr', 'en'] as l (l)}<a class:on={data.locale === l} href="?kind={data.kind}&locale={l}">{l.toUpperCase()}</a>{/each}
</div>

<div class="grid">
	<Card title={data.viewedVersion ? L(`Contenu de la version ${data.viewedVersion} (non publié)`, `Content of version ${data.viewedVersion} (not published)`) : data.current ? L(`Version en vigueur : v${data.current.version}`, `Current version: v${data.current.version}`) : L('Aucune version en base : texte d’origine du site', 'No version saved yet: original site text')}>
		<form method="POST" action="?/save" class="stack" use:enhance={() => async ({ result, update }) => { await update({ reset: false }); if (result.type === 'success') { toastSuccess(L('Nouvelle version publiée, la précédente est conservée', 'New version published, the previous one is kept')); await goto(`?kind=${data.kind}&locale=${data.locale}`, { invalidateAll: true, noScroll: true }); } }}>
			<FormAlert {form} />
			<input type="hidden" name="kind" value={data.kind} /><input type="hidden" name="locale" value={data.locale} />
			<Input label={L('Titre', 'Title')} name="title" bind:value={title} />
			<Input label={L('Libellé de la version (ex. Version 2027)', 'Version label (e.g. 2027 version)')} name="label" bind:value={label} />
			<Textarea label="Markdown" name="body" bind:value={body} rows={22} />
			<div><Button type="submit" variant="brand">{L('Sauvegarder et publier', 'Save and publish')}</Button></div>
		</form>
	</Card>
	<Card title={L('Historique', 'History')} padded={false}>
		<Table caption={L('Versions', 'Versions')}>
			<thead><tr><th>v</th><th>{L('Date', 'Date')}</th><th>{L('Libellé', 'Label')}</th><th></th></tr></thead>
			<tbody>
				{#each data.history as h (h.id)}
					<tr>
						<td>{h.version}{#if h.is_current} <Badge tone="success">{L('en vigueur', 'current')}</Badge>{/if}</td>
						<td>{formatDate(h.created_at, i18n.locale, true)}</td><td>{h.label ?? '—'}</td>
						<td><div class="act">
							<a class="cell-link" href="?kind={data.kind}&locale={data.locale}&view={h.id}">{L('Voir', 'View')}</a>
							{#if !h.is_current}<form method="POST" action="?/restore" use:enhance={() => async ({ update }) => { await update({ reset: false }); await invalidateAll(); }}><input type="hidden" name="id" value={h.id} /><button class="cell-link" type="submit">{L('Republier', 'Republish')}</button></form>{/if}
						</div></td>
					</tr>
				{:else}
					<tr><td colspan="4" class="muted">{L('Aucune version enregistrée.', 'No saved version.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>
</div>

<style lang="scss">
	.tabs { display: flex; gap: 0.4rem; margin-bottom: 1rem; flex-wrap: wrap; a { padding: 0.45rem 0.9rem; border-radius: var(--radius-pill); border: 1px solid var(--border-strong); font-size: var(--fs-sm); font-weight: 700; color: var(--fg-muted); text-decoration: none; &.on { background: var(--primary); border-color: var(--primary); color: var(--primary-fg); } } .sep { width: 1rem; } }
	.grid { display: grid; grid-template-columns: minmax(0, 1fr) 460px; gap: 1.25rem; align-items: start; @media (max-width: 1200px) { grid-template-columns: 1fr; } }
	.act { display: flex; gap: 0.7rem; form { display: inline; } button { background: none; border: 0; cursor: pointer; padding: 0; } }
</style>
