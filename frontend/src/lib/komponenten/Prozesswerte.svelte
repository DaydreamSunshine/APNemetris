<script lang="ts">
	import type { Schemas } from '#lib/api/client.ts';
	import { datum, ganzzahl, zahl } from '#lib/format.ts';

	interface Props {
		drehmoment: Schemas['Verteilungswerte'] | null;
		winkel: Schemas['Verteilungswerte'] | null;
		grenzwerte: Schemas['Grenzwertversion'][];
	}

	let { drehmoment, winkel, grenzwerte }: Props = $props();

	const zeilen = $derived(
		[
			{ name: 'Drehmoment', v: drehmoment },
			{ name: 'Winkel', v: winkel }
		].filter((z): z is { name: string; v: Schemas['Verteilungswerte'] } => z.v !== null)
	);
</script>

{#if zeilen.length}
	<table class="tabelle">
		<thead>
			<tr>
				<th>Messgröße (Erstversuch)</th>
				<th class="zahl">n</th>
				<th class="zahl">Median</th>
				<th class="zahl">P25 – P75</th>
				<th class="zahl">Mittel ± SD</th>
				<th class="zahl">Min – Max</th>
				<th class="zahl">Überlaufcodes</th>
			</tr>
		</thead>
		<tbody>
			{#each zeilen as { name, v } (name)}
				<tr>
					<td>{name} ({v.einheit})</td>
					<td class="zahl">{ganzzahl(v.anzahl)}</td>
					<td class="zahl">{zahl(v.median)}</td>
					<td class="zahl">{zahl(v.p25)} – {zahl(v.p75)}</td>
					<td class="zahl">{zahl(v.mittelwert)} ± {zahl(v.standardabweichung)}</td>
					<td class="zahl">{zahl(v.minimum)} – {zahl(v.maximum)}</td>
					<td class="zahl">{ganzzahl(v.anzahl_ausgeschlossen)}</td>
				</tr>
			{/each}
		</tbody>
	</table>
	<p class="hilfetext fuss">
		Überlaufcodes (999,99 / 99,99 / 0,0) sind markiert, nicht gelöscht, und fließen nicht in die
		Statistik ein.
	</p>
{/if}

{#if grenzwerte.length}
	<table class="tabelle">
		<thead>
			<tr>
				<th>Konfiguration</th>
				<th>Station / SPS</th>
				<th>Beschreibung</th>
				<th class="zahl">Drehmoment (Nm)</th>
				<th class="zahl">Winkel (°)</th>
				<th>Beobachtet</th>
				<th class="zahl">Vorgänge</th>
			</tr>
		</thead>
		<tbody>
			{#each grenzwerte as g (g.konfiguration_id)}
				<tr>
					<td class="mono">#{g.konfiguration_id}</td>
					<td>{g.station} / {g.station_sps}</td>
					<td>{g.beschreibung}</td>
					<td class="zahl">{zahl(g.drehmoment_min, 1)} – {zahl(g.drehmoment_max, 1)}</td>
					<td class="zahl">{zahl(g.winkel_min, 1)} – {zahl(g.winkel_max, 1)}</td>
					<td>{datum(g.erstmals_gesehen)} – {datum(g.zuletzt_gesehen)}</td>
					<td class="zahl">{ganzzahl(g.anzahl_vorgaenge)}</td>
				</tr>
			{/each}
		</tbody>
	</table>
	<p class="hilfetext fuss">
		Grenzwerte wie geliefert; jede abweichende Kombination ist eine eigene Version.
	</p>
{/if}

<style>
	.fuss {
		margin: var(--abstand-2) 0 var(--abstand-4);
	}
</style>
