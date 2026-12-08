<script lang="ts">
	import { enhance } from '$app/forms';
	import { invalidateAll } from '$app/navigation';
	import { ArrowLeft, Ban, RotateCcw } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Avatar, Badge, Button, Card, FormAlert, Input, Modal, PageHeader, Table, Textarea } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
	const o = $derived(data.org);
	let open = $state(false);
	let typed = $state('');
	let reason = $state('');
	const matches = $derived(typed.trim().toLowerCase() === data.adminEmail.toLowerCase() && data.adminEmail !== '');
	const day = (d?: string | null) => (d ? formatDate(d, i18n.locale) : '—');
	const live = (s: string) =>
		({ sandbox: L('Sandbox', 'Sandbox'), identity_pending: L('Identité en cours', 'Identity pending'), identity_approved: L('Identité validée', 'Identity approved'), identity_rejected: L('Identité refusée', 'Identity rejected'), live: 'Live' })[s] ?? s;
	const action = $derived(o.is_active ? '?/suspend' : '?/reactivate');
</script>

<svelte:head><title>{o.name} · Kafintech</title></svelte:head>
<PageHeader title={o.name} subtitle={L('Fiche de l’organisation', 'Organization profile')}>
	{#snippet actions()}
		<Button href="/app/admin/tenants" variant="ghost">{#snippet icon()}<ArrowLeft size={18} />{/snippet}{L('Retour', 'Back')}</Button>
		<Button variant={o.is_active ? 'danger' : 'brand'} onclick={() => { typed = ''; reason = ''; open = true; }}>
			{#snippet icon()}{#if o.is_active}<Ban size={18} />{:else}<RotateCcw size={18} />{/if}{/snippet}
			{o.is_active ? L('Suspendre', 'Suspend') : L('Réactiver', 'Reactivate')}
		</Button>
	{/snippet}
</PageHeader>

<div class="grid">
	<Card title={L('Informations', 'Details')}>
		<dl>
			<dt>{L('Statut du compte', 'Account status')}</dt>
			<dd><Badge tone={o.is_active ? 'success' : 'danger'} dot>{o.is_active ? L('Actif', 'Active') : L('Suspendu', 'Suspended')}</Badge></dd>
			{#if !o.is_active}<dt>{L('Suspendu le', 'Suspended on')}</dt><dd>{day(o.suspended_at)}{o.suspended_reason ? ` — ${o.suspended_reason}` : ''}</dd>{/if}
			<dt>{L('Forfait souscrit', 'Subscribed plan')}</dt><dd>{#if o.plan}<Badge tone="success">{o.plan}</Badge>{#if o.subscribed_at} · {day(o.subscribed_at)}{/if}{:else}{L('Aucun', 'None')}{/if}</dd>
			<dt>{L('Parcours Live', 'Live journey')}</dt><dd>{live(o.live_status)}</dd>
			<dt>{L('Identité validée le', 'Identity decided on')}</dt><dd>{day(o.identity_decided_at)}</dd>
			<dt>{L('Compte créé le', 'Account created')}</dt><dd>{day(o.created_at)}</dd>
			<dt>{L('Crédits restants', 'Credits left')}</dt><dd>{o.credits_balance}</dd>
		</dl>
	</Card>
	<Card title={L('Membres', 'Members')} padded={false}>
		<Table caption={L('Membres', 'Members')}>
			<thead><tr><th>{L('Membre', 'Member')}</th><th>{L('Rôle', 'Role')}</th><th>{L('E-mail', 'Email')}</th><th>{L('Dernière connexion', 'Last sign-in')}</th></tr></thead>
			<tbody>
				{#each o.members as m (m.id)}
					<tr>
						<td><div class="who"><Avatar name={m.full_name} size={30} /><b>{m.full_name}</b></div></td>
						<td>{i18n.t(`roles.${m.role}`)}</td>
						<td>{m.email} {#if !m.email_verified}<Badge tone="warning">{L('non vérifié', 'unverified')}</Badge>{/if}</td>
						<td>{m.last_login_at ? formatDate(m.last_login_at, i18n.locale, true) : '—'}</td>
					</tr>
				{:else}
					<tr><td colspan="4" class="muted">{L('Aucun membre.', 'No member.')}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>
</div>

<Modal bind:open title={o.is_active ? L('Suspendre cette organisation ?', 'Suspend this organization?') : L('Réactiver cette organisation ?', 'Reactivate this organization?')} description={o.is_active ? L('Les membres seront déconnectés et les clés API cesseront de fonctionner. Action réversible.', 'Members will be signed out and API keys will stop working. This can be reversed.') : L('Les membres pourront à nouveau se connecter.', 'Members will be able to sign in again.')}>
	<form method="POST" {action} class="confirm" use:enhance={() => async ({ result, update }) => { await update({ reset: false }); if (result.type === 'success') { open = false; await invalidateAll(); } }}>
		<FormAlert {form} />
		<p>{L('Pour confirmer, saisissez votre adresse e-mail', 'To confirm, type your email address')} <b>{data.adminEmail}</b></p>
		<Input label={L('Votre e-mail', 'Your email')} name="confirm_email" type="email" autocomplete="off" bind:value={typed} />
		{#if o.is_active}<Textarea label={L('Motif (facultatif)', 'Reason (optional)')} name="reason" bind:value={reason} />{/if}
		<Button type="submit" variant={o.is_active ? 'danger' : 'brand'} disabled={!matches}>{o.is_active ? L('Suspendre', 'Suspend') : L('Réactiver', 'Reactivate')}</Button>
	</form>
</Modal>

<style lang="scss">
	.grid { display: grid; grid-template-columns: 380px 1fr; gap: 1.25rem; align-items: start; @media (max-width: 960px) { grid-template-columns: 1fr; } }
	dl { display: grid; grid-template-columns: auto 1fr; gap: 0.7rem 1rem; margin: 0; dt { color: var(--fg-muted); font-size: var(--fs-sm); } dd { margin: 0; font-weight: 600; } }
	.who { display: flex; align-items: center; gap: 0.6rem; }
	.confirm { display: grid; gap: 1rem; }
</style>
