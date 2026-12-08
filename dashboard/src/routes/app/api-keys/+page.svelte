<script lang="ts">
	import { enhance } from '$app/forms';
	import { FlaskConical, Lock, RefreshCw, ShieldCheck } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { KeyField } from '$lib/components/api-keys';
	import { GoLive } from '$lib/components/credits';
	import { Badge, Card, PageHeader } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	const k = $derived(data.keys);
	let busy = $state<string | null>(null);
	const askRotate = (env: string) => ({ cancel }: any) => {
		if (!confirm(env === 'production' ? L('Remplacer la clé Live ? L’ancienne cessera de fonctionner immédiatement.', 'Replace the Live key? The old one stops working immediately.') : L('Remplacer la clé Sandbox ? L’ancienne cessera de fonctionner.', 'Replace the Sandbox key? The old one stops working.'))) return cancel();
		busy = env;
		return async ({ update }: any) => { await update({ reset: false, invalidateAll: true }); busy = null; };
	};
</script>

<svelte:head><title>{L('Clés API', 'API keys')} · IZI LENS</title></svelte:head>
<PageHeader title={L('Clés API', 'API keys')} subtitle={L('Votre clé Sandbox est prête dès l’inscription : copiez-la à tout moment et testez avec vos crédits de test. Pour la production, validez l’identité de votre organisation puis choisissez un forfait.', 'Your Sandbox key is ready at sign-up: copy it any time and test with your test credits. For production, verify your organization’s identity then pick a plan.')} />

{#if form?.error && !form?.mode}<p class="err" role="alert">{form.error}</p>{/if}

<div class="stack">
	<div class="grid">
		<Card title={L('Clé Sandbox (test)', 'Sandbox key (test)')}>
			<p class="muted"><FlaskConical size={15} /> {L('Utilisable tant que vos crédits de test ne sont pas épuisés.', 'Usable until your test credits run out.')}</p>
			{#if k.sandbox}
				<KeyField value={k.sandbox.key} prefix={k.sandbox.prefix} />
				<p class="meta"><Badge tone="success" dot>{L('Active', 'Active')}</Badge> {L('Créée le', 'Created')} {formatDate(k.sandbox.created_at, i18n.locale)} · {L('dernier usage', 'last used')} {k.sandbox.last_used_at ? formatDate(k.sandbox.last_used_at, i18n.locale, true) : L('jamais', 'never')}</p>
				<form method="POST" action="?/rotate" use:enhance={askRotate('sandbox')}><input type="hidden" name="environment" value="sandbox" /><button class="link" disabled={busy === 'sandbox'}><RefreshCw size={14} /> {L('Remplacer la clé (en cas de fuite)', 'Replace key (if leaked)')}</button></form>
			{/if}
			<p class="credits"><b>{k.credits_balance}</b> {L('crédits disponibles', 'credits available')}</p>
		</Card>

		<Card title={L('Clé Live (production)', 'Live key (production)')}>
			{#if k.live}
				<p class="muted"><ShieldCheck size={15} /> {L('Identité et forfait validés : votre clé Live est active.', 'Identity and plan validated: your Live key is active.')}</p>
				<KeyField value={k.live.key} prefix={k.live.prefix} />
				<p class="meta"><Badge tone="success" dot>{L('Active', 'Active')}</Badge> {L('Créée le', 'Created')} {formatDate(k.live.created_at, i18n.locale)}</p>
				<form method="POST" action="?/rotate" use:enhance={askRotate('production')}><input type="hidden" name="environment" value="production" /><button class="link" disabled={busy === 'production'}><RefreshCw size={14} /> {L('Remplacer la clé (en cas de fuite)', 'Replace key (if leaked)')}</button></form>
			{:else}
				<p class="muted"><Lock size={15} /> {k.live_status === 'identity_approved' ? L('Identité validée. Choisissez un forfait en facturation : la clé Live apparaîtra ici.', 'Identity approved. Pick a plan in Billing: the Live key will appear here.') : L('Verrouillée : validez l’identité de votre organisation ci-dessous, puis souscrivez un forfait.', 'Locked: verify your organization’s identity below, then subscribe to a plan.')}</p>
			{/if}
		</Card>
	</div>

	{#if data.credits && k.live_status !== 'live'}<GoLive credits={data.credits} documents={data.documents} form={form as any} />{/if}
</div>

<style lang="scss">
	.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 1.2rem; }
	.muted { display: flex; gap: 0.4rem; align-items: flex-start; font-size: var(--fs-sm); margin: 0 0 1rem; color: var(--fg-muted); }
	.meta { font-size: var(--fs-xs); color: var(--fg-muted); margin: 0.8rem 0; }
	.credits { margin-top: 1rem; font-size: var(--fs-sm); b { font-size: 1.3rem; } }
	.link { display: inline-flex; gap: 0.4rem; align-items: center; background: none; border: 0; color: var(--fg-muted); font-size: var(--fs-xs); font-weight: 700; cursor: pointer; padding: 0; &:hover { color: var(--danger); } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; margin-bottom: 1rem; }
</style>
