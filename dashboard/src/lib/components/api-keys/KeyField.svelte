<script lang="ts">
	import { Eye, EyeOff } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { CopyButton } from '$lib/components/shared';

	/** Clé API affichée masquée, avec bouton œil et bouton « Copier » (utilisable à tout moment). */
	let { value, prefix }: { value: string | null; prefix: string } = $props();
	const en = $derived(getI18n().locale === 'en');
	let shown = $state(false);
</script>

{#if value}
	<div class="field">
		<code>{shown ? value : `${prefix}${'•'.repeat(24)}`}</code>
		<button type="button" class="eye" onclick={() => (shown = !shown)} aria-label={shown ? (en ? 'Hide' : 'Masquer') : en ? 'Show' : 'Afficher'}>{#if shown}<EyeOff size={17} />{:else}<Eye size={17} />{/if}</button>
		<CopyButton text={value} size="md" />
	</div>
{:else}
	<p class="lost">{en ? 'This key predates the copy feature. Use “Replace key” to get a new, copyable one.' : 'Cette clé date d’avant la fonction de copie. Utilisez « Remplacer la clé » pour en obtenir une nouvelle, copiable.'}</p>
{/if}

<style lang="scss">
	.field { display: flex; align-items: center; gap: 0.5rem; padding: 0.6rem 0.8rem; border: 1px solid var(--border-strong); border-radius: var(--radius); background: var(--surface-2); min-width: 0; }
	code { flex: 1; min-width: 0; overflow-x: auto; white-space: nowrap; font-size: 0.85rem; }
	.eye { display: grid; place-items: center; width: 34px; height: 34px; border: 0; background: none; color: var(--fg-muted); cursor: pointer; border-radius: var(--radius-sm); &:hover { color: var(--fg); background: var(--surface-3); } }
	.lost { font-size: var(--fs-sm); color: var(--warning); margin: 0; }
</style>
