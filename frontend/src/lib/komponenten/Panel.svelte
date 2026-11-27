<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		titel: string;
		/** Orange Titelleiste für besonders wichtige Bereiche. */
		hervorgehoben?: boolean;
		aktionen?: Snippet;
		children: Snippet;
	}

	let { titel, hervorgehoben = false, aktionen, children }: Props = $props();
</script>

<section class="panel">
	<header class:hervorgehoben>
		<h3>{titel}</h3>
		{#if aktionen}
			<div class="aktionen">{@render aktionen()}</div>
		{/if}
	</header>
	<div class="inhalt">
		{@render children()}
	</div>
</section>

<style>
	.panel {
		overflow: hidden;
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-panel);
		background: var(--farbe-flaeche);
	}

	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--abstand-4);
		min-height: 48px;
		padding: var(--abstand-2) var(--abstand-4);
		border-bottom: 1px solid var(--farbe-rahmen);
	}

	header.hervorgehoben {
		min-height: 32px;
		padding-block: 0;
		border-bottom: none;
		background: var(--farbe-akzent);
		color: var(--farbe-dunkel);
	}

	header.hervorgehoben h3 {
		font-size: 15px;
	}

	.aktionen {
		display: flex;
		gap: var(--abstand-2);
	}

	.inhalt {
		padding: var(--abstand-4);
	}
</style>
