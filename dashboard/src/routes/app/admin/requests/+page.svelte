<script lang="ts">
	import { enhance } from '$app/forms';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { translate } from '$lib/i18n/translate';
	import { formatDate } from '$lib/utils/format';
	import { Badge, Button, Card, FormAlert, PageHeader, Table, Textarea } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const tr = (k: string) => translate(i18n.locale, k);

	const statuses: Record<string, [string, string]> = {
		new: ['Nouvelle', 'New'],
		in_review: ['En cours', 'In review'],
		contacted: ['Contactée', 'Contacted'],
		qualified: ['Qualifiée', 'Qualified'],
		closed: ['Clôturée', 'Closed']
	};
	// Mêmes transitions que le back-end.
	const next: Record<string, string[]> = { new: ['in_review', 'closed'], in_review: ['contacted', 'qualified', 'closed'], contacted: ['in_review', 'qualified', 'closed'], qualified: ['contacted', 'closed'], closed: ['in_review'] };
	const label = (s: string) => L(...(statuses[s] ?? [s, s]));
	const tone = (s: string) => (s === 'new' ? 'warning' : s === 'closed' ? 'neutral' : 'success');
	const href = (extra: Record<string, string | number>) => `?${new URLSearchParams({ status: data.status, page: String(data.page), ...Object.fromEntries(Object.entries(extra).map(([k, v]) => [k, String(v)])) })}`;
	let note = $state('');

	const sector = $derived.by(() => {
		const c = data.current;
		if (!c?.sector) return '';
		const other = c.contact.sector_other;
		return tr(other ? `mk.lead.others.${other}` : `mk.lead.sectors.${c.sector}`);
	});
	const details = $derived.by(() => {
		const c = data.current;
		if (!c) return [];
		return [
			[L('Nom', 'Name'), c.contact.full_name],
			[L('Entreprise', 'Company'), c.contact.company],
			[L('Fonction', 'Role'), c.contact.role],
			['E-mail', c.contact.email],
			[L('Téléphone', 'Phone'), c.contact.phone],
			[L('Pays', 'Country'), c.country],
			[L('Siège social', 'Headquarters'), c.contact.headquarters],
			[L('Secteur', 'Sector'), sector],
			[L('Nombre de marchés', 'Number of markets'), c.contact.markets ? tr(`mk.lead.marketOptions.${c.contact.markets}`) : ''],
			[L('Services', 'Services'), c.services.join(', ')],
			[L('Objet', 'Subject'), c.contact.subject]
		].filter(([, v]) => v);
	});
</script>

<svelte:head><title>{L('Demandes de contact', 'Contact requests')} · Kafintech</title></svelte:head>
<PageHeader title={L('Demandes de contact', 'Contact requests')} subtitle={L('Messages envoyés depuis le formulaire du site.', 'Messages sent through the website form.')} />

<div class="tabs">
	<a class:on={!data.status} href="?">{L('Toutes', 'All')}</a>
	{#each Object.keys(statuses) as s (s)}<a class:on={data.status === s} href="?status={s}">{label(s)}</a>{/each}
</div>

<FormAlert {form} />

<div class="grid" class:split={data.current}>
	<Card padded={false}>
		<Table caption={L('Demandes', 'Requests')}>
			<thead><tr><th>{L('Référence', 'Reference')}</th><th>{L('Reçue le', 'Received')}</th><th>{L('Pays', 'Country')}</th><th>{L('Statut', 'Status')}</th></tr></thead>
			<tbody>
				{#each data.requests as r (r.id)}
					<tr>
						<td><a class="cell-link" href={href({ id: r.id })}>{r.reference}</a></td>
						<td>{formatDate(r.created_at, i18n.locale, true)}</td>
						<td>{r.country ?? '—'}</td>
						<td><Badge tone={tone(r.status)}>{label(r.status)}</Badge></td>
					</tr>
				{:else}
					<tr><td colspan="4" class="muted">{L('Aucune demande.', 'No request.')}</td></tr>
				{/each}
			</tbody>
		</Table>
		{#if data.total > 20}
			<div class="pager">
				{#if data.page > 1}<a class="cell-link" href={href({ page: data.page - 1 })}>{L('Précédent', 'Previous')}</a>{/if}
				<span>{data.page} / {Math.ceil(data.total / 20)}</span>
				{#if data.page * 20 < data.total}<a class="cell-link" href={href({ page: data.page + 1 })}>{L('Suivant', 'Next')}</a>{/if}
			</div>
		{/if}
	</Card>

	{#if data.current}
		{@const c = data.current}
		<Card title={c.reference}>
			<div class="stack">
				<dl>{#each details as [k, v] (k)}<dt>{k}</dt><dd>{v}</dd>{/each}</dl>
				<p class="message">{c.contact.message}</p>
				<a class="cell-link" href="mailto:{c.contact.email}?subject={encodeURIComponent(c.reference)}">{L('Répondre par e-mail', 'Reply by email')}</a>
				<div class="buttons">
					{#each next[c.status] ?? [] as s (s)}
						<form method="POST" action="?/status" use:enhance><input type="hidden" name="id" value={c.id} /><input type="hidden" name="status" value={s} /><Button type="submit" size="sm" variant="outline">{label(s)}</Button></form>
					{/each}
				</div>
				{#each c.events.filter((e: any) => e.event_type === 'note') as e (e.seq)}<p class="note"><small>{formatDate(e.created_at, i18n.locale, true)}</small>{e.note}</p>{/each}
				<form method="POST" action="?/note" class="stack" use:enhance={() => async ({ result, update }) => { await update({ reset: false }); if (result.type === 'success') note = ''; }}>
					<input type="hidden" name="id" value={c.id} />
					<Textarea label={L('Note interne', 'Internal note')} name="note" bind:value={note} rows={3} required minlength={2} maxlength={1000} />
					<div><Button type="submit" size="sm" variant="brand">{L('Ajouter', 'Add')}</Button></div>
				</form>
			</div>
		</Card>
	{/if}
</div>

<style lang="scss">
	.tabs { display: flex; gap: 0.4rem; margin-bottom: 1rem; flex-wrap: wrap; a { padding: 0.45rem 0.9rem; border-radius: var(--radius-pill); border: 1px solid var(--border-strong); font-size: var(--fs-sm); font-weight: 700; color: var(--fg-muted); text-decoration: none; &.on { background: var(--primary); border-color: var(--primary); color: var(--primary-fg); } } }
	.grid { display: grid; gap: 1.25rem; align-items: start; &.split { grid-template-columns: minmax(0, 1fr) 420px; } @media (max-width: 1100px) { &.split { grid-template-columns: 1fr; } } }
	.pager { display: flex; gap: 1rem; justify-content: center; padding: 0.8rem; font-size: var(--fs-sm); }
	dl { display: grid; grid-template-columns: auto 1fr; gap: 0.35rem 1rem; font-size: var(--fs-sm); } dt { color: var(--fg-muted); } dd { font-weight: 700; margin: 0; overflow-wrap: anywhere; }
	.message { white-space: pre-wrap; overflow-wrap: anywhere; background: var(--surface-2, var(--surface)); border: 1px solid var(--border); border-radius: var(--radius); padding: 0.9rem; }
	.buttons { display: flex; gap: 0.5rem; flex-wrap: wrap; }
	.note { display: grid; font-size: var(--fs-sm); small { color: var(--fg-muted); } }
</style>
