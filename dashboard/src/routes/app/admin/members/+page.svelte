<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { Avatar, Badge, Card, PageHeader, Table } from '$lib/components/shared';

	let { data } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
</script>

<svelte:head><title>{L('Membres Kafintech', 'Kafintech members')} · Kafintech</title></svelte:head>
<PageHeader title={L('Membres Kafintech', 'Kafintech members')} subtitle={L('Comptes de l’équipe qui administre la plateforme et traite les vérifications. Les utilisateurs d’une entreprise cliente sont dans la fiche de son organisation.', 'Accounts of the team that runs the platform and processes verifications. A client company’s users are on its organization page.')} />
<Card padded={false}>
	<Table caption={L('Membres', 'Members')}>
		<thead><tr><th>{L('Membre', 'Member')}</th><th>{L('Rôle', 'Role')}</th><th>{L('Statut', 'Status')}</th><th>{L('Dernière connexion', 'Last sign-in')}</th></tr></thead>
		<tbody>
			{#each data.members as m (m.id)}
				<tr>
					<td><div class="who"><Avatar name={m.full_name} size={32} /><div><b>{m.full_name}</b><small>{m.email}</small></div></div></td>
					<td>{i18n.t(`roles.${m.role}`)}</td>
					<td><Badge tone={m.is_active ? 'success' : 'neutral'} dot>{m.is_active ? L('Actif', 'Active') : L('Inactif', 'Inactive')}</Badge></td>
					<td>{m.last_login_at ? formatDate(m.last_login_at, i18n.locale, true) : '—'}</td>
				</tr>
			{/each}
		</tbody>
	</Table>
</Card>

<style lang="scss">
	.who { display: flex; align-items: center; gap: 0.7rem; div { display: grid; } small { color: var(--fg-muted); font-size: var(--fs-xs); } }
</style>
