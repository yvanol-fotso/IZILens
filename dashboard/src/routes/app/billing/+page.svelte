<script lang="ts">
	import { CreditCard, FileText, Gauge } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { enhance } from '$app/forms';
	import { PlanCards, PriceControls, UsageRates } from '$lib/components/billing';
	import type { Currency, Cycle, Plan } from '$lib/config/pricing';
	import mkFr from '$lib/i18n/mk.fr';
	import mkEn from '$lib/i18n/mk.en';
	import { Badge, Button, Card, EmptyState, PageHeader } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const money = (v: number | string | null | undefined, cur?: string | null) =>
		v == null ? '—' : new Intl.NumberFormat(en ? 'en-GB' : 'fr-FR', { style: 'currency', currency: cur || 'EUR' }).format(Number(v));
	const svc = (k: string) =>
		({ 'kyc.case': 'KYC', 'kyb.case': 'KYB', 'liveness.session': 'Liveness', 'ocr.page': 'OCR' })[k] ?? k;
	const stName = (s: string) => ({ paid: L('Payée', 'Paid'), issued: L('Émise', 'Issued'), open: L('À payer', 'Due'), void: L('Annulée', 'Void') })[s] ?? s;
	const tone = (s: string) => (s === 'paid' ? 'success' : s === 'issued' || s === 'open' ? 'warning' : 'neutral') as 'success' | 'warning' | 'neutral';
	const sub = $derived(data.subscription);
	const cons = $derived(data.consumption);
	const approved = $derived(data.credits && (data.credits.live_status === 'identity_approved' || data.credits.live_status === 'live'));
	const rates = $derived((en ? mkEn : mkFr).rates);
	let currency = $state<Currency>('CAD');
	let cycle = $state<Cycle>('monthly');
	let chosen = $state('');
	let formEl = $state<HTMLFormElement>();
	let busy = $state(false);
	const choose = (plan: Plan) => {
		chosen = plan;
		queueMicrotask(() => formEl?.requestSubmit());
	};
</script>

<svelte:head><title>{L('Facturation', 'Billing')} · IZI LENS</title></svelte:head>
<PageHeader title={L('Facturation', 'Billing')} subtitle={L('Votre abonnement, la consommation du mois en cours et vos factures.', 'Your subscription, this month’s usage and your invoices.')} />

<div class="stack">
	<Card title={L('Forfaits', 'Plans')} description={L('Mêmes forfaits et mêmes prix que sur le site public. Choisir un forfait valide votre abonnement, ajoute vos crédits et génère votre clé Live.', 'Same plans and prices as the public website. Choosing a plan validates your subscription, adds your credits and generates your Live key.')}>
		{#if form?.error}<p class="err" role="alert">{form.error}</p>{/if}
		{#if !approved}
			<p class="gate">{L('Pour souscrire, validez d’abord l’identité de votre organisation (pièce + liveness) dans', 'To subscribe, first verify your organization’s identity (ID + liveness) in')} <a href="/app/api-keys">{L('Clés API', 'API keys')}</a>.</p>
		{/if}
		<PriceControls bind:currency bind:cycle />
		<PlanCards data={data.pricing} {currency} {cycle}>
			{#snippet action(plan)}
				{@const active = data.credits?.plan_code === plan}
				<Button variant={plan === 'business' ? 'brand' : 'outline'} block disabled={busy || !approved || active} onclick={() => choose(plan)}>
					{active ? L('Forfait actuel', 'Current plan') : L('Choisir ce forfait', 'Choose plan')}
				</Button>
			{/snippet}
		</PlanCards>
		<h3 class="usage-title">{rates.usageTitle}</h3>
		<UsageRates data={data.pricing} {currency} />
		<form bind:this={formEl} method="POST" action="?/subscribe" use:enhance={() => { busy = true; return async ({ update }) => { await update({ reset: false }); busy = false; }; }}>
			<input type="hidden" name="plan_code" value={chosen} /><input type="hidden" name="currency" value={currency} /><input type="hidden" name="cycle" value={cycle} />
		</form>
		<p class="note">{L('Aucun paiement en ligne n’est branché pour le moment : la souscription est enregistrée et facturée par Kafintech.', 'No online payment is connected yet: the subscription is recorded and invoiced by Kafintech.')}</p>
	</Card>
	<Card title={L('Abonnement', 'Subscription')}>
		{#if sub}
			<div class="row">
				<div><CreditCard size={20} /> <b>{L('Abonnement actif', 'Active subscription')}</b></div>
				<Badge tone="success" dot>{L('Actif', 'Active')}</Badge>
				<span class="muted">{L('Depuis le', 'Since')} {sub.started_at} · {L('Devise', 'Currency')} {sub.currency}</span>
			</div>
		{:else}
			<p class="muted">{L('Aucun abonnement actif pour le moment : l’équipe Kafintech configurera votre formule. Vous pouvez déjà utiliser la plateforme.', 'No active subscription yet: the Kafintech team will set up your plan. You can already use the platform.')}</p>
		{/if}
	</Card>

	<Card title={L('Consommation du mois', 'This month’s usage')} description={cons ? `${cons.period_start} → ${cons.period_end}` : undefined}>
		{#if cons && cons.lines?.length}
			<ul class="use">
				{#each cons.lines as l (l.event_type)}<li><Gauge size={16} /><span>{svc(l.event_type)}</span><b>{l.quantity}</b></li>{/each}
			</ul>
			{#if cons.estimated_total != null}<p class="est">{L('Estimation', 'Estimate')} : <b>{money(cons.estimated_total, cons.currency)}</b></p>{/if}
		{:else}
			<p class="muted">{L('Aucune consommation ce mois-ci.', 'No usage this month.')}</p>
		{/if}
	</Card>

	<Card title={L('Factures', 'Invoices')} padded={false}>
		{#if data.error}<p class="err" role="alert">{data.error}</p>{/if}
		{#if data.invoices.length === 0}
			<EmptyState icon={FileText} title={L('Aucune facture', 'No invoice')} description={L('Vos factures apparaîtront ici dès leur émission.', 'Your invoices will appear here once issued.')} />
		{:else}
			<div class="scroll"><table>
				<thead><tr><th>{L('N°', 'No.')}</th><th>{L('Période', 'Period')}</th><th class="n">{L('Total', 'Total')}</th><th>{L('Statut', 'Status')}</th></tr></thead>
				<tbody>
					{#each data.invoices as inv (inv.id)}
						<tr><td class="mono">{inv.number ?? '—'}</td><td>{formatDate(inv.period_start, i18n.locale)} → {formatDate(inv.period_end, i18n.locale)}</td><td class="n">{money(inv.total, inv.currency)}</td><td><Badge tone={tone(inv.status)} dot>{stName(inv.status)}</Badge></td></tr>
					{/each}
				</tbody>
			</table></div>
		{/if}
	</Card>
</div>

<style lang="scss">
	.row { display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; font-size: var(--fs-sm); }
	.use { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.5rem; li { display: flex; align-items: center; gap: 0.6rem; padding: 0.55rem 0.8rem; border-radius: var(--radius-sm); background: var(--surface-2); span { flex: 1; } } }
	.est { margin: 0.8rem 0 0; font-size: var(--fs-sm); }
	.scroll { overflow-x: auto; } table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); min-width: 520px; th { text-align: left; font-size: var(--fs-xs); color: var(--fg-muted); padding: 0.8rem 1rem; border-bottom: 1px solid var(--border); } td { padding: 0.8rem 1rem; border-bottom: 1px solid var(--border); } .n { text-align: right; } .mono { font-family: var(--font-mono); } }
	.err { color: var(--danger); padding: 0.8rem 1rem; }
	.gate { background: var(--warning-bg); color: var(--warning); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); a { text-decoration: underline; } }
	.usage-title { margin: 1.8rem 0 0.8rem; font-size: var(--fs-lg); }
	.note { margin-top: 1rem; font-size: var(--fs-xs); color: var(--fg-muted); }
</style>
