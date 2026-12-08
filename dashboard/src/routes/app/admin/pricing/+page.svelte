<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { PricingEditor } from '$lib/components/billing';
	import { Card, PageHeader, Table } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const L = (fr: string, e: string) => (i18n.locale === 'en' ? e : fr);
</script>

<svelte:head><title>{L('Tarifs', 'Pricing')} · Kafintech</title></svelte:head>
<PageHeader title={L('Tarifs et forfaits', 'Pricing and plans')} subtitle={L('Une seule grille pour le site public et la facturation de l’application. Chaque enregistrement crée une nouvelle version ; les précédentes restent consultables.', 'One grid for the public website and in-app billing. Each save creates a new version; previous ones stay available.')} />
{#key data.pricing.version}<PricingEditor pricing={data.pricing} currencies={data.currencies} {form} canWrite={true} stepUp={false} />{/key}
<div class="hist">
	<Card title={L('Historique des versions', 'Version history')} padded={false}>
		<Table caption={L('Versions', 'Versions')}>
			<thead><tr><th>Version</th><th>{L('Enregistrée le', 'Saved on')}</th><th>{L('Motif', 'Reason')}</th></tr></thead>
			<tbody>
				{#each data.history as h (h.id)}
					<tr><td>v{h.version}</td><td>{formatDate(h.created_at, i18n.locale, true)}</td><td>{h.reason ?? '—'}</td></tr>
				{/each}
			</tbody>
		</Table>
	</Card>
</div>

<style>
	.hist { margin-top: 1.25rem; }
</style>
