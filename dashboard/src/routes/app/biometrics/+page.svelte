<script lang="ts">
	import { SessionsBoard } from '$lib/components/liveness';
	let { data } = $props();
</script>

<svelte:head><title>Liveness · IZI LENS</title></svelte:head>
<SessionsBoard mode="liveness" items={data.items} total={data.total} pageNo={data.pageNo} pageSize={data.pageSize} stats={data.stats} error={data.error} />
