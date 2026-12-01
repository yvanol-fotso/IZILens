<script lang="ts">
	import { enhance } from '$app/forms';
	import { ImageUp, ScanFace, X } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { kycText } from './kycText';

	export interface DocumentOption {
		value: string; // "CM:cni_cm"
		label: string;
		sides: string[];
	}

	let {
		documents,
		livenessAvailable,
		form
	}: {
		documents: DocumentOption[];
		livenessAvailable: boolean;
		form?: { ok?: boolean; message?: string } | null;
	} = $props();

	const i18n = getI18n();
	const tx = $derived(kycText(i18n.locale));
	const MAX = 8 * 1024 * 1024;

	let documentValue = $state('');
	let withLiveness = $state(false);
	let sending = $state(false);
	let localError = $state<string | null>(null);
	let previews = $state<Record<'front' | 'back', string | null>>({ front: null, back: null });
	let inputs: Record<'front' | 'back', HTMLInputElement | null> = { front: null, back: null };

	$effect(() => {
		if (!documentValue && documents.length) documentValue = documents[0].value;
	});
	$effect(() => () => {
		for (const url of Object.values(previews)) if (url) URL.revokeObjectURL(url);
	});

	function pick(side: 'front' | 'back', file: File | undefined) {
		localError = null;
		if (previews[side]) URL.revokeObjectURL(previews[side]!);
		if (!file) {
			previews[side] = null;
			return;
		}
		if (file.size > MAX) {
			localError = tx.fileTooBig;
			clear(side);
			return;
		}
		previews[side] = URL.createObjectURL(file);
	}

	function clear(side: 'front' | 'back') {
		const input = inputs[side];
		if (input) input.value = '';
		if (previews[side]) URL.revokeObjectURL(previews[side]!);
		previews[side] = null;
	}

	function drop(side: 'front' | 'back', event: DragEvent) {
		event.preventDefault();
		const file = event.dataTransfer?.files?.[0];
		const input = inputs[side];
		if (!file || !input) return;
		const transfer = new DataTransfer();
		transfer.items.add(file);
		input.files = transfer.files;
		pick(side, file);
	}

	const message = $derived(localError ?? (form && form.ok === false ? form.message : null));
</script>

<form
	method="POST"
	enctype="multipart/form-data"
	class="card"
	use:enhance={({ cancel }) => {
		if (!inputs.front?.files?.length) {
			localError = tx.fileRequired;
			cancel();
			return;
		}
		sending = true;
		return async ({ update }) => {
			await update({ reset: false });
			sending = false;
		};
	}}
>
	<div class="grid2">
		<label class="field">
			<span class="lbl">{tx.document}</span>
			<select name="document" bind:value={documentValue} required>
				{#each documents as d (d.value)}<option value={d.value}>{d.label}</option>{/each}
			</select>
			<small>{tx.documentHint}</small>
		</label>
		<label class="field">
			<span class="lbl">{tx.reference}</span>
			<input name="reference" maxlength="64" autocomplete="off" />
			<small>{tx.referenceHint}</small>
		</label>
	</div>

	<div class="grid2">
		{#each ['front', 'back'] as const as side (side)}
			<div class="field">
				<span class="lbl">{side === 'front' ? tx.front : tx.back}</span>
				<label
					class="drop"
					class:has={previews[side]}
					ondragover={(e) => e.preventDefault()}
					ondrop={(e) => drop(side, e)}
				>
					<input
						bind:this={inputs[side]}
						type="file"
						name={side}
						accept="image/jpeg,image/png"
						onchange={(e) => pick(side, (e.currentTarget as HTMLInputElement).files?.[0])}
					/>
					{#if previews[side]}
						<img src={previews[side]} alt={side === 'front' ? tx.front : tx.back} />
						<span class="chg">{tx.change}</span>
					{:else}
						<ImageUp size={28} />
						<b>{tx.dropHint}</b>
						<small>{tx.formatHint}</small>
					{/if}
				</label>
				{#if previews[side]}
					<button type="button" class="rm" onclick={() => clear(side)}><X size={14} />{tx.remove}</button>
				{/if}
			</div>
		{/each}
	</div>

	<label class="opt" class:off={!livenessAvailable}>
		<input type="checkbox" name="liveness" value="1" bind:checked={withLiveness} disabled={!livenessAvailable} />
		<span class="ic"><ScanFace size={20} /></span>
		<span class="tx">
			<b>{tx.withLiveness}</b>
			<small>{livenessAvailable ? tx.withLivenessHint : tx.livenessDisabled}</small>
		</span>
	</label>

	{#if message}<p class="err" role="alert">{message}</p>{/if}

	<div class="actions">
		<button type="submit" class="btn primary" disabled={sending}>{sending ? tx.starting : tx.start}</button>
		<a href="/app/verifications" class="btn ghost">{tx.cancel}</a>
	</div>
</form>

<style lang="scss">
	.card { display: grid; gap: 1.4rem; padding: 1.5rem; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm); }
	.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; @media (max-width: 720px) { grid-template-columns: 1fr; } }
	.field { display: grid; gap: 0.4rem; align-content: start; }
	.lbl { font-weight: 700; font-size: var(--fs-sm); }
	small { color: var(--fg-muted); font-size: var(--fs-xs); }
	select, input:not([type]), input[name='reference'] { height: 44px; padding: 0 0.85rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); &:focus { outline: 3px solid var(--ring); border-color: var(--primary); } }
	.drop { position: relative; display: grid; place-items: center; gap: 0.35rem; text-align: center; min-height: 190px; padding: 1rem; border: 2px dashed var(--border-strong); border-radius: var(--radius); background: var(--surface-2); color: var(--fg-muted); cursor: pointer; overflow: hidden; transition: border-color 0.2s;
		&:hover { border-color: var(--primary); }
		input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
		b { color: var(--fg); font-size: var(--fs-sm); }
		&.has { padding: 0; border-style: solid; }
		img { width: 100%; height: 100%; max-height: 260px; object-fit: contain; background: #0b1a30; }
		.chg { position: absolute; bottom: 0.6rem; right: 0.6rem; background: rgb(7 27 53 / 0.8); color: #fff; font-size: var(--fs-xs); font-weight: 700; padding: 0.25rem 0.6rem; border-radius: var(--radius-pill); }
	}
	.rm { justify-self: start; display: inline-flex; align-items: center; gap: 0.3rem; background: none; border: 0; color: var(--danger); font-size: var(--fs-xs); font-weight: 700; padding: 0; }
	.opt { display: flex; gap: 0.85rem; align-items: flex-start; padding: 1rem; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); cursor: pointer;
		input { margin-top: 0.3rem; width: 18px; height: 18px; accent-color: var(--primary); }
		.ic { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 10px; background: var(--primary-soft); color: var(--primary); flex-shrink: 0; }
		.tx { display: grid; gap: 0.2rem; }
		&.off { opacity: 0.65; cursor: not-allowed; }
	}
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); }
	.actions { display: flex; gap: 0.6rem; flex-wrap: wrap; }
	.btn { display: inline-flex; align-items: center; justify-content: center; height: 44px; padding: 0 1.25rem; border-radius: var(--radius-sm); font-weight: 700; font-size: var(--fs-sm); border: 0; text-decoration: none;
		&.primary { background: var(--primary); color: var(--primary-fg); &:hover { background: var(--primary-hover); } &:disabled { opacity: 0.6; cursor: wait; } }
		&.ghost { background: none; color: var(--fg-muted); &:hover { color: var(--fg); background: var(--surface-2); } }
	}
</style>
