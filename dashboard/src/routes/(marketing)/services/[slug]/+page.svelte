<script lang="ts">
	import { serviceBySlug } from '$lib/config/services';
	import { PhotoMosaic } from '$lib/components/marketing';
	import { SERVICE_PHOTOS } from '$lib/components/marketing/photos';
	import { ServiceDetail } from '$lib/components/services';
	let { data } = $props();
	const service = $derived(serviceBySlug(data.slug)!);
</script>

<ServiceDetail {service} />
{#if SERVICE_PHOTOS[data.slug]}<PhotoMosaic ids={SERVICE_PHOTOS[data.slug]} pad="3rem" />{/if}
