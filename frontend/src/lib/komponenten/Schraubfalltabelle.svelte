<script lang="ts">
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, type Query, type Schemas } from '#lib/api/client.ts';
	import { ganzzahl, zahl, zeitpunkt } from '#lib/format.ts';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';
	import { bewertungStufe } from '#lib/status.ts';

	/** Drilldown auf einzelne Erstversuche (paginiert, Logik im Backend). */
	interface Props {
		filter: Query<'/api/schraubfaelle'>;
	}

	let { filter }: Props = $props();

	const abfrage = new Abfrage<Schemas['SchraubfaelleAntwort']>();
	let seite = $state(1);
	let nurAuffaellige = $state(true);
	const seitengroesse = 25;

	$effect(() => {
		const query = { ...filter, seite, seitengroesse, nur_auffaellige: nurAuffaellige };
		void abfrage.laden(() => apiGet('/api/schraubfaelle', { query }));
	});

	const seiten = $derived(
		abfrage.daten ? Math.max(1, Math.ceil(abfrage.daten.gesamt / seitengroesse)) : 1
	);

	function richtungZeichen(r: Schemas['Richtung']): string {
		return r === 'unter' ? '↓' : r === 'ueber' ? '↑' : '';
	}
</script>

<div class="werkzeug">
	<label>
		<input type="checkbox" bind:checked={nurAuffaellige} onchange={() => (seite = 1)} />
		nur auffällige Erstversuche (Klasse ≠ OK)
	</label>
	{#if abfrage.daten}
		<span class="hilfetext">{ganzzahl(abfrage.daten.gesamt)} Treffer, neueste zuerst</span>
	{/if}
</div>

<Zustand
	laedt={abfrage.laedt}
	fehler={abfrage.fehler}
	leer={!abfrage.daten || abfrage.daten.eintraege.length === 0}
	leerTitel="Keine Erstversuche im gewählten Kontext"
	erneut={abfrage.erneut}
>
	{#if abfrage.daten}
		<div class="scroll">
			<table class="tabelle">
				<thead>
					<tr>
						<th>Zeitpunkt</th>
						<th>Produkt</th>
						<th>Stelle</th>
						<th>Klasse</th>
						<th>SPS</th>
						<th class="zahl">Versuche</th>
						<th class="zahl">Drehmoment (Nm)</th>
						<th class="zahl">Grenzen</th>
						<th class="zahl">Winkel (°)</th>
						<th class="zahl">Grenzen</th>
						<th>Endergebnis</th>
					</tr>
				</thead>
				<tbody>
					{#each abfrage.daten.eintraege as f (f.schraubfall_id)}
						<tr>
							<td>{zeitpunkt(f.produktionszeitpunkt)}</td>
							<td class="mono">{f.produkt_kennung}</td>
							<td>{f.schraubstelle}</td>
							<td>
								<StatusPill stufe={bewertungStufe[f.bewertung]} text="{f.modus} {f.klasse}" />
							</td>
							<td class="mono">{f.sps_status}</td>
							<td class="zahl">{f.versuchsanzahl}</td>
							<td class="zahl">
								{richtungZeichen(f.drehmoment_richtung)}
								{zahl(f.drehmoment_ist)}{f.ist_ueberlauf ? ' *' : ''}
							</td>
							<td class="zahl">{zahl(f.drehmoment_min, 1)} – {zahl(f.drehmoment_max, 1)}</td>
							<td class="zahl">{richtungZeichen(f.winkel_richtung)} {zahl(f.winkel_ist)}</td>
							<td class="zahl">{zahl(f.winkel_min, 1)} – {zahl(f.winkel_max, 1)}</td>
							<td class="mono">{f.endergebnis_sps_status ?? '–'}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<div class="blaettern">
			<button class="knopf" disabled={seite <= 1} onclick={() => (seite -= 1)}>Zurück</button>
			<span class="hilfetext">Seite {seite} von {seiten}</span>
			<button class="knopf" disabled={seite >= seiten} onclick={() => (seite += 1)}>Weiter</button>
			<span class="hilfetext">
				↓/↑ = unter/über Grenze · * = Überlaufcode, unverändert gespeichert
			</span>
		</div>
	{/if}
</Zustand>

<style>
	.werkzeug,
	.blaettern {
		display: flex;
		align-items: center;
		gap: var(--abstand-3);
		margin-bottom: var(--abstand-3);
	}

	.blaettern {
		margin: var(--abstand-3) 0 0;
	}

	.scroll {
		overflow-x: auto;
	}

	label {
		display: flex;
		align-items: center;
		gap: var(--abstand-2);
		font: var(--text-tabelle);
	}
</style>
