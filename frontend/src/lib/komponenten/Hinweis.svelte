<script lang="ts">
	import type { Snippet } from 'svelte';

	/** Lade-, Leer- und Fehlerzustand (Design-Guideline, Abschnitt 14). */
	interface Props {
		art: 'laden' | 'leer' | 'fehler';
		titel: string;
		/** Bei Fehlern: was der Anwender jetzt tun kann. */
		text?: string;
		children?: Snippet;
	}

	let { art, titel, text, children }: Props = $props();
</script>

<div class="hinweis {art}" role={art === 'fehler' ? 'alert' : 'status'}>
	{#if art === 'laden'}
		<span class="spinner" aria-hidden="true"></span>
	{/if}
	<div class="texte">
		<p class="titel">{titel}</p>
		{#if text}
			<p class="hilfetext">{text}</p>
		{/if}
	</div>
	{#if children}
		<div>{@render children()}</div>
	{/if}
</div>

<style>
	.hinweis {
		display: flex;
		align-items: center;
		gap: var(--abstand-3);
		padding: var(--abstand-4);
		border: 1px dashed var(--farbe-rahmen);
		border-radius: var(--radius-panel);
		background: var(--farbe-flaeche-sekundaer);
	}

	.texte {
		display: grid;
		flex: 1;
		gap: var(--abstand-1);
	}

	.titel {
		font-weight: 600;
	}

	.fehler {
		border: 1px solid var(--status-kritisch);
		border-left-width: 4px;
		background: var(--farbe-flaeche);
	}

	.spinner {
		width: 16px;
		height: 16px;
		border: 2px solid var(--farbe-rahmen);
		border-top-color: var(--farbe-dunkelgrau);
		border-radius: 50%;
		animation: drehen 0.8s linear infinite;
	}

	@keyframes drehen {
		to {
			transform: rotate(360deg);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.spinner {
			animation-duration: 3s;
		}
	}
</style>
