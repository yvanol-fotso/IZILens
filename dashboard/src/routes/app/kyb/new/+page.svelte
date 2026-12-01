<script lang="ts">
	import { enhance } from '$app/forms';
	import { ArrowLeft, Plus, Trash2, Upload } from '@lucide/svelte';
	import { getI18n } from '$lib/i18n/index.svelte';
	import { kybText, DOC_TYPES } from '$lib/components/kyb/kybText';

	let { form } = $props();
	const i18n = getI18n();
	const tx = $derived(kybText(i18n.locale));
	type Person = { full_name: string; role?: string; nationality?: string; ownership_pct?: number | null };
	let directors = $state<Person[]>([{ full_name: '', role: '', nationality: '' }]);
	let ubos = $state<Person[]>([]);
	let busy = $state(false);
	const v = (k: string) => (form as any)?.values?.[k] ?? '';
	const COUNTRIES = ['CM', 'CI', 'SN', 'GA', 'CG', 'CD', 'TD', 'CF', 'GQ', 'BJ', 'BF', 'ML', 'NE', 'TG', 'GN', 'FR', 'BE', 'NG', 'GH', 'MA', 'TN', 'US', 'GB'];
</script>

<svelte:head><title>{tx.newCase} · IZI LENS</title></svelte:head>

<a class="back" href="/app/kyb"><ArrowLeft size={16} />{tx.back}</a>
<h1>{tx.newTitle}</h1>
<p class="muted sub">{tx.newSubtitle}</p>

{#if form?.error}<p class="err" role="alert">{form.error}</p>{/if}

<form
	method="POST"
	enctype="multipart/form-data"
	use:enhance={() => {
		busy = true;
		return async ({ update }) => {
			await update({ reset: false });
			busy = false;
		};
	}}
>
	<section class="card">
		<h2>{tx.company}</h2>
		<div class="grid">
			<label class="wide">{tx.fields.company_name} *<input name="company_name" required maxlength="200" value={v('company_name')} /></label>
			<label>{tx.fields.registration_number} *<input name="registration_number" required maxlength="64" value={v('registration_number')} placeholder="RC/DLA/2020/B/1234" /></label>
			<label>{tx.fields.country_code} *
				<select name="country_code" required value={v('country_code') || 'CM'}>
					{#each COUNTRIES as c (c)}<option value={c}>{c}</option>{/each}
				</select>
			</label>
			<label>{tx.fields.legal_form}<input name="legal_form" maxlength="60" value={v('legal_form')} placeholder="SARL, SA, SAS…" /></label>
			<label>{tx.fields.tax_id}<input name="tax_id" maxlength="64" value={v('tax_id')} /></label>
			<label>{tx.fields.incorporation_date}<input type="date" name="incorporation_date" value={v('incorporation_date')} /></label>
			<label>{tx.fields.contact_email}<input type="email" name="contact_email" maxlength="200" value={v('contact_email')} /></label>
			<label class="wide">{tx.fields.address}<input name="address" maxlength="300" value={v('address')} /></label>
			<label>{tx.fields.website}<input name="website" maxlength="200" value={v('website')} placeholder="https://" /></label>
			<label>{tx.fields.reference}<input name="reference" maxlength="64" value={v('reference')} /></label>
		</div>
	</section>

	<section class="card">
		<h2>{tx.people}</h2>
		<h3>{tx.directors}</h3>
		{#each directors as p, i (i)}
			<div class="person">
				<input placeholder={tx.fullName} bind:value={p.full_name} />
				<input placeholder={tx.role} bind:value={p.role} />
				<input placeholder={tx.nationality} maxlength="2" bind:value={p.nationality} />
				<button type="button" class="icon" title={tx.remove} onclick={() => directors.splice(i, 1)}><Trash2 size={16} /></button>
			</div>
		{/each}
		<button type="button" class="ghost" onclick={() => directors.push({ full_name: '', role: '', nationality: '' })}><Plus size={15} />{tx.addDirector}</button>

		<h3>{tx.ubos}</h3>
		{#each ubos as p, i (i)}
			<div class="person">
				<input placeholder={tx.fullName} bind:value={p.full_name} />
				<input placeholder={tx.nationality} maxlength="2" bind:value={p.nationality} />
				<input type="number" min="0" max="100" step="0.01" placeholder={tx.ownership} bind:value={p.ownership_pct} />
				<button type="button" class="icon" title={tx.remove} onclick={() => ubos.splice(i, 1)}><Trash2 size={16} /></button>
			</div>
		{/each}
		<button type="button" class="ghost" onclick={() => ubos.push({ full_name: '', nationality: '', ownership_pct: null })}><Plus size={15} />{tx.addUbo}</button>
		<input type="hidden" name="directors" value={JSON.stringify(directors)} />
		<input type="hidden" name="ubos" value={JSON.stringify(ubos)} />
	</section>

	<section class="card">
		<h2>{tx.documents}</h2>
		<p class="muted hint">{tx.docHint}</p>
		<div class="docs">
			{#each DOC_TYPES as dt (dt)}
				<label class="doc">
					<span><Upload size={15} />{tx.docs[dt]}</span>
					<input type="file" name={dt} accept="application/pdf,image/jpeg,image/png" required={dt === 'registration_certificate'} multiple={dt === 'other'} />
				</label>
			{/each}
		</div>
	</section>

	<div class="actions"><button class="btn primary" disabled={busy}>{busy ? tx.submitting : tx.submit}</button></div>
</form>

<style lang="scss">
	.back { display: inline-flex; align-items: center; gap: 0.3rem; font-size: var(--fs-sm); color: var(--fg-muted); margin-bottom: 0.8rem; }
	h1 { font-size: var(--fs-2xl, 1.6rem); }
	.sub { font-size: var(--fs-sm); margin: 0.3rem 0 1.2rem; }
	form { display: grid; gap: 1rem; max-width: 960px; }
	.card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1.2rem; box-shadow: var(--shadow-sm); display: grid; gap: 0.8rem;
		h2 { font-size: var(--fs-lg, 1.1rem); } h3 { font-size: var(--fs-sm); color: var(--fg-muted); margin-top: 0.4rem; }
	}
	.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 0.8rem; .wide { grid-column: 1 / -1; } }
	label { display: grid; gap: 0.35rem; font-size: var(--fs-xs); font-weight: 700; color: var(--fg-muted); }
	input, select { height: 40px; padding: 0 0.7rem; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--fg); font: inherit; font-size: var(--fs-sm); font-weight: 400; min-width: 0; }
	.person { display: grid; grid-template-columns: 2fr 1.3fr 1fr 40px; gap: 0.5rem; @media (max-width: 640px) { grid-template-columns: 1fr 40px; input:not(:first-child) { grid-column: 1; } } }
	.icon { display: grid; place-items: center; height: 40px; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface); color: var(--danger); cursor: pointer; }
	.ghost { justify-self: start; display: inline-flex; align-items: center; gap: 0.3rem; border: 1px dashed var(--border-strong); background: transparent; color: var(--primary); border-radius: var(--radius-sm); padding: 0.45rem 0.8rem; font-weight: 700; font-size: var(--fs-sm); cursor: pointer; }
	.hint { font-size: var(--fs-xs); }
	.docs { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 0.7rem; }
	.doc { border: 1px solid var(--border); border-radius: var(--radius); padding: 0.75rem; background: var(--surface-2);
		span { display: inline-flex; align-items: center; gap: 0.35rem; color: var(--fg); }
		input { height: auto; padding: 0.35rem 0; border: 0; background: transparent; font-size: var(--fs-xs); }
	}
	.actions { display: flex; justify-content: flex-end; }
	.btn { display: inline-flex; align-items: center; gap: 0.4rem; height: 44px; padding: 0 1.3rem; border: 0; border-radius: var(--radius-sm); font-weight: 700; font-size: var(--fs-sm); cursor: pointer; &.primary { background: var(--primary); color: var(--primary-fg); } &:disabled { opacity: 0.6; cursor: wait; } }
	.err { color: var(--danger); background: var(--danger-bg); padding: 0.7rem 0.9rem; border-radius: var(--radius-sm); font-weight: 600; font-size: var(--fs-sm); margin-bottom: 1rem; max-width: 960px; }
</style>
