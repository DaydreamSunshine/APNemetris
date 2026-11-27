<script lang="ts">
	import type { Schemas } from '#lib/api/client.ts';
	import { ganzzahl, prozent } from '#lib/format.ts';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import { bewertungStufe, bewertungText } from '#lib/status.ts';

	/** Verteilung der Qualitätsklassen (Fehlermodi M0–M7) je Erstversuch. */
	interface Props {
		modi: Schemas['Modusanteil'][];
		mitReferenz?: boolean;
	}

	let { modi, mitReferenz = true }: Props = $props();

	// OK dominiert stark; Balken beziehen sich auf den größten Nicht-OK-Anteil.
	const maximum = $derived(
		Math.max(1e-9, ...modi.filter((m) => m.klasse !== 'OK').map((m) => m.anteil ?? 0))
	);
</script>

<table class="tabelle">
	<thead>
		<tr>
			<th>Modus</th>
			<th>Klasse</th>
			<th>Bewertung</th>
			<th class="zahl">Anzahl</th>
			<th class="zahl">Anteil</th>
			<th aria-hidden="true"></th>
			{#if mitReferenz}<th class="zahl">Referenz</th>{/if}
		</tr>
	</thead>
	<tbody>
		{#each modi as m (m.klasse)}
			<tr title={m.regel}>
				<td class="mono">{m.modus}</td>
				<td>{m.bezeichnung}</td>
				<td>
					<StatusPill stufe={bewertungStufe[m.bewertung]} text={bewertungText[m.bewertung]} />
				</td>
				<td class="zahl">{ganzzahl(m.anzahl)}</td>
				<td class="zahl">{prozent(m.anteil, 3)}</td>
				<td class="balkenzelle">
					{#if m.klasse !== 'OK' && m.anteil}
						<span class="balken" style:width="{Math.max(2, ((m.anteil ?? 0) / maximum) * 100)}%"
						></span>
					{/if}
				</td>
				{#if mitReferenz}<td class="zahl">{prozent(m.referenzanteil, 3)}</td>{/if}
			</tr>
		{/each}
	</tbody>
</table>
<p class="hilfetext fuss">
	Klassifikation je Erstversuch nach fester Prüfreihenfolge; Regel per Tooltip. Balken relativ zum
	größten Fehlermodus.
</p>

<style>
	.balkenzelle {
		width: 160px;
	}

	.balken {
		display: block;
		height: 8px;
		border-radius: 0 4px 4px 0;
		background: #257de0;
	}

	.fuss {
		margin-top: var(--abstand-2);
	}
</style>
