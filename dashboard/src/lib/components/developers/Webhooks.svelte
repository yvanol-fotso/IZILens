<script lang="ts">
	import { enhance } from '$app/forms';
	import { Trash2, Webhook } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Badge, Card } from '$lib/components/shared';

	let { hooks, deliveries, open, form }: { hooks: any[]; deliveries: any[]; open: string | null; form?: any } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	let busy = $state(false);
</script>

<Card title="Webhooks" description={L('Recevez un appel signé sur votre serveur à chaque nouveau dossier ou changement de statut décidé par Kafintech.', 'Get a signed call on your server for each new file or status change decided by Kafintech.')}>
	{#if form?.error}<p class="err" role="alert">{form.error}</p>{/if}
	{#if form?.created}
		<div class="secret" role="status">
			<b>{L('Secret de signature (affiché une seule fois)', 'Signing secret (shown once)')}</b>
			<code>{form.created.secret}</code>
			<small>{L('Il sert à vérifier l’en-tête X-IZILens-Signature. Copiez-le maintenant.', 'Use it to verify the X-IZILens-Signature header. Copy it now.')}</small>
		</div>
	{/if}

	{#if hooks.length}
		<ul class="list">
			{#each hooks as h (h.id)}
				<li>
					<Webhook size={18} />
					<div><b class="u">{h.url}</b><small>{h.events.join(', ')}{#if h.description} · {h.description}{/if}</small></div>
					<Badge tone={h.is_active ? 'success' : 'neutral'} dot>{h.is_active ? L('Actif', 'Active') : L('Désactivé', 'Disabled')}</Badge>
					<a href="?deliveries={h.id}">{L('Livraisons', 'Deliveries')}</a>
					{#if h.is_active}
						<form method="POST" action="?/remove" use:enhance><input type="hidden" name="id" value={h.id} /><button class="ic" title={L('Désactiver', 'Disable')}><Trash2 size={16} /></button></form>
					{/if}
				</li>
			{/each}
		</ul>
	{:else}<p class="muted">{L('Aucun webhook déclaré.', 'No webhook declared.')}</p>{/if}

	{#if open}
		<h4>{L('Dernières livraisons', 'Recent deliveries')}</h4>
		{#if deliveries.length}
			<ul class="list">{#each deliveries as d (d.id)}<li><span class="ev">{d.event_type}</span><Badge tone={d.status === 'delivered' ? 'success' : d.status === 'failed' ? 'danger' : 'warning'} dot>{d.status}</Badge><small>{d.last_status_code ?? '—'} · {d.attempts} {L('essai(s)', 'attempt(s)')} · {formatDate(d.created_at, i18n.locale, true)}</small></li>{/each}</ul>
		{:else}<p class="muted">{L('Aucune livraison.', 'No delivery.')}</p>{/if}
	{/if}

	<form method="POST" action="?/create" class="add" use:enhance={() => { busy = true; return async ({ update }) => { await update(); busy = false; }; }}>
		<h4>{L('Ajouter un webhook', 'Add a webhook')}</h4>
		<input name="url" type="url" required placeholder="https://votre-serveur.com/webhooks/izilens" />
		<input name="description" maxlength="120" placeholder={L('Description (facultatif)', 'Description (optional)')} />
		<div class="ev-opts">
			<label><input type="checkbox" name="events" value="case.created" checked /> case.created</label>
			<label><input type="checkbox" name="events" value="case.status_changed" checked /> case.status_changed</label>
		</div>
		<button disabled={busy}>{L('Ajouter', 'Add')}</button>
	</form>
</Card>

<style lang="scss">
	.list { list-style: none; margin: 0 0 1rem; padding: 0; display: grid; gap: 0.5rem; li { display: flex; align-items: center; gap: 0.7rem; padding: 0.65rem 0.8rem; border: 1px solid var(--border); border-radius: var(--radius); flex-wrap: wrap; div { flex: 1; min-width: 0; display: grid; } small { color: var(--fg-muted); font-size: var(--fs-xs); } .u { overflow-wrap: anywhere; font-size: var(--fs-sm); } .ev { font-family: var(--font-mono); font-size: var(--fs-xs); flex: 1; } a { font-size: var(--fs-sm); font-weight: 700; } } }
	.ic { display: grid; place-items: center; width: 34px; height: 34px; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--danger); cursor: pointer; }
	.add { display: grid; gap: 0.6rem; max-width: 560px; margin-top: 1rem; input:not([type='checkbox']) { height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; } button { justify-self: start; height: 40px; padding: 0 1.2rem; border: 0; border-radius: var(--radius-sm); background: var(--primary); color: var(--primary-fg); font-weight: 700; cursor: pointer; } }
	.ev-opts { display: flex; gap: 1rem; flex-wrap: wrap; font-size: var(--fs-sm); font-family: var(--font-mono); }
	h4 { margin: 1rem 0 0.5rem; font-size: var(--fs-sm); }
	.secret { display: grid; gap: 0.3rem; padding: 0.8rem 1rem; margin-bottom: 1rem; background: var(--warning-bg); border-radius: var(--radius-sm); code { overflow-wrap: anywhere; font-weight: 700; } small { color: var(--fg-muted); } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.6rem 0.8rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); margin-bottom: 0.8rem; }
</style>
