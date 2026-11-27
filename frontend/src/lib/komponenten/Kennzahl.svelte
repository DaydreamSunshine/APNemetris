<script lang="ts">
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import type { Statusstufe } from '#lib/status.ts';

	/**
	 * Kennzahl mit Kontext. Zeitraum und Fallzahl sind Pflicht: eine Zahl ohne
	 * Bezugsrahmen ist nach der Design-Guideline keine belastbare Aussage.
	 */
	interface Props {
		bezeichnung: string;
		/** Bereits formatierter Wert, z. B. aus `#lib/format`. */
		wert: string;
		einheit?: string;
		zeitraum?: string;
		/** Formatierte Fallzahl mit Bezug, z. B. "1.258 Schraubfälle". */
		fallzahl?: string;
		/** Vergleichswert mit Herkunft, z. B. "Referenz August: 97,87 %". */
		referenz?: string;
		/** Bewertung des Vergleichs mit der Referenz, immer mit Text. */
		status?: { stufe: Statusstufe; text: string };
	}

	let { bezeichnung, wert, einheit, zeitraum, fallzahl, referenz, status }: Props = $props();
</script>

<div class="kennzahl">
	<div class="kopf">
		<span class="bezeichnung">{bezeichnung}</span>
		{#if status}<StatusPill stufe={status.stufe} text={status.text} />{/if}
	</div>
	<div class="wert">
		{wert}{#if einheit}<span class="einheit">{einheit}</span>{/if}
	</div>
	{#if fallzahl || zeitraum}
		<div class="hilfetext">{[fallzahl, zeitraum].filter(Boolean).join(' · ')}</div>
	{/if}
	{#if referenz}
		<div class="hilfetext">{referenz}</div>
	{/if}
</div>

<style>
	.kennzahl {
		display: grid;
		gap: var(--abstand-1);
		padding: var(--abstand-3) var(--abstand-4);
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-panel);
		background: var(--farbe-flaeche);
	}

	.kopf {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--abstand-2);
		min-height: 24px;
	}

	.bezeichnung {
		color: var(--farbe-dunkelgrau);
		font: 600 13px/1.3 var(--schrift);
	}

	.wert {
		font: 700 28px/1.15 var(--schrift);
		font-variant-numeric: tabular-nums;
	}

	.einheit {
		margin-left: var(--abstand-1);
		color: var(--farbe-dunkelgrau);
		font-size: 15px;
		font-weight: 600;
	}
</style>
