<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		titel: string;
		/** Fachliche Frage, die die Seite beantwortet. */
		beschreibung?: string;
		aktionen?: Snippet;
	}

	let { titel, beschreibung, aktionen }: Props = $props();
</script>

<svelte:head>
	<title>{titel} · Schraubprozessdaten</title>
</svelte:head>

<header>
	<div>
		<h1>{titel}</h1>
		{#if beschreibung}
			<p class="hilfetext">{beschreibung}</p>
		{/if}
	</div>
	{#if aktionen}
		<div class="aktionen">{@render aktionen()}</div>
	{/if}
</header>

<style>
	header {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		gap: var(--abstand-4);
	}

	header > div:first-child {
		display: grid;
		gap: var(--abstand-1);
	}

	.aktionen {
		display: flex;
		gap: var(--abstand-2);
	}
</style>
