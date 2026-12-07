<script lang="ts">
	import { enhance } from '$app/forms';
	import { FlaskConical, Lock, Rocket, ShieldCheck } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { formatDate } from '$lib/utils/format';
	import { KeyRevealModal } from '$lib/components/api-keys';
	import { Badge, Card, PageHeader } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const en = $derived(i18n.locale === 'en');
	const L = (fr: string, e: string) => (en ? e : fr);
	let created = $state<{ name: string; key: string } | null>(null);
	let busy = $state<string | null>(null);
	const active = (env: string) => data.keys.find((k: any) => k.environment === env && !k.revoked_at && k.is_active);
	const sandbox = $derived(active('sandbox'));
	const live = $derived(active('production'));
	const liveReady = $derived(data.credits?.live_status === 'live');
	const enh = (key: string) => () => {
		busy = key;
		return async ({ result, update }: any) => {
			if (result.type === 'success' && result.data?.created) created = result.data.created;
			await update({ reset: false, invalidateAll: true });
			busy = null;
		};
	};
</script>

<svelte:head><title>{L('Clés API', 'API keys')} · IZI LENS</title></svelte:head>
<PageHeader title={L('Clés API', 'API keys')} subtitle={L('Une clé sandbox pour tester avec vos crédits de test, puis une clé Live après validation de votre identité et de votre forfait.', 'One sandbox key to test with your test credits, then a Live key once your identity and plan are validated.')} />

{#if form?.message}<p class="err" role="alert">{form.message}</p>{/if}

<div class="grid">
	<Card title={L('Clé Sandbox (test)', 'Sandbox key (test)')}>
		<p class="muted"><FlaskConical size={15} /> {L('Une seule clé. Elle consomme vos crédits de test. Pour la remplacer, révoquez-la puis générez-en une nouvelle.', 'A single key. It uses your test credits. To replace it, revoke it then generate a new one.')}</p>
		{#if sandbox}
			<div class="key"><code>{sandbox.prefix}…</code><Badge tone="success" dot>{L('Active', 'Active')}</Badge><small>{L('Créée le', 'Created')} {formatDate(sandbox.created_at, i18n.locale)} · {L('dernier usage', 'last used')} {sandbox.last_used_at ? formatDate(sandbox.last_used_at, i18n.locale, true) : L('jamais', 'never')}</small></div>
			<form method="POST" action="?/revoke" use:enhance={({ cancel }) => { if (!confirm(L('Révoquer cette clé ? Les appels en cours échoueront.', 'Revoke this key? Calls using it will fail.'))) cancel(); return enh('rv')(); }}>
				<input type="hidden" name="id" value={sandbox.id} />
				<button class="btn danger" disabled={busy === 'rv'}>{L('Révoquer', 'Revoke')}</button>
			</form>
		{:else}
			<form method="POST" action="?/create" use:enhance={enh('sb')}>
				<input type="hidden" name="environment" value="sandbox" /><input type="hidden" name="name" value="Sandbox" />
				<button class="btn primary" disabled={busy === 'sb'}>{L('Générer ma clé Sandbox', 'Generate my Sandbox key')}</button>
			</form>
		{/if}
		<p class="credits"><b>{data.credits?.credits_balance ?? 0}</b> {L('crédits disponibles', 'credits available')}</p>
	</Card>

	<Card title={L('Clé Live (production)', 'Live key (production)')}>
		{#if liveReady}
			<p class="muted"><ShieldCheck size={15} /> {L('Identité et forfait validés : votre clé Live est disponible.', 'Identity and plan validated: your Live key is available.')}</p>
			{#if live}
				<div class="key"><code>{live.prefix}…</code><Badge tone="success" dot>{L('Active', 'Active')}</Badge><small>{L('Créée le', 'Created')} {formatDate(live.created_at, i18n.locale)}</small></div>
				<form method="POST" action="?/revoke" use:enhance={({ cancel }) => { if (!confirm(L('Révoquer la clé Live ?', 'Revoke the Live key?'))) cancel(); return enh('rl')(); }}>
					<input type="hidden" name="id" value={live.id} /><button class="btn danger" disabled={busy === 'rl'}>{L('Révoquer', 'Revoke')}</button>
				</form>
			{:else}
				<form method="POST" action="?/create" use:enhance={enh('lv')}>
					<input type="hidden" name="environment" value="production" /><input type="hidden" name="name" value="Live" />
					<button class="btn primary" disabled={busy === 'lv'}>{L('Générer ma clé Live', 'Generate my Live key')}</button>
				</form>
			{/if}
		{:else}
			<p class="muted"><Lock size={15} /> {L('Verrouillée : validez votre identité puis un forfait pour obtenir votre clé Live.', 'Locked: validate your identity then a plan to get your Live key.')}</p>
			<a class="btn primary" href="/app/billing"><Rocket size={16} />{L('Passer en Live', 'Go live')}</a>
		{/if}
	</Card>
</div>
<KeyRevealModal bind:created />

<style lang="scss">
	.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 1.2rem; max-width: 960px; }
	.muted { display: flex; gap: 0.4rem; align-items: flex-start; font-size: var(--fs-sm); margin-bottom: 1rem; }
	.key { display: flex; gap: 0.7rem; align-items: center; flex-wrap: wrap; margin-bottom: 0.9rem; code { font-weight: 700; } small { color: var(--fg-muted); font-size: var(--fs-xs); } }
	.credits { margin-top: 1rem; font-size: var(--fs-sm); b { font-size: 1.3rem; } }
	.btn { display: inline-flex; gap: 0.4rem; align-items: center; height: 40px; padding: 0 1.1rem; border-radius: var(--radius-sm); border: 0; font-weight: 700; font-size: var(--fs-sm); text-decoration: none; cursor: pointer; &.primary { background: var(--primary); color: var(--primary-fg); } &.danger { background: var(--danger-bg); color: var(--danger); } &:disabled { opacity: 0.5; } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; margin-bottom: 1rem; }
</style>
