<script lang="ts">
	import { getI18n } from '$lib/i18n/index.svelte';
	import { moduleEnabled } from '$lib/config/modules';
	import { NewVerificationForm, kycText } from '$lib/components/kyc';
	import { PageHeader } from '$lib/components/shared';

	let { data, form } = $props();
	const i18n = getI18n();
	const tx = $derived(kycText(i18n.locale));
	const livenessAvailable = $derived(moduleEnabled(data.user, 'liveness'));
</script>

<PageHeader title={tx.newTitle} subtitle={tx.newSubtitle} />
<div class="wrap"><NewVerificationForm documents={data.documents} {livenessAvailable} {form} /></div>

<style>
	.wrap { max-width: 900px; }
</style>
