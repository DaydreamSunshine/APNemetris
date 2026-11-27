<script lang="ts">
	import { onMount } from 'svelte';
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, apiPost, apiUpload, fehlertext, type Schemas } from '#lib/api/client.ts';
	import { auswahlLaden } from '#lib/auswahl.svelte.ts';
	import { datum, ganzzahl, zahl, zeitpunkt } from '#lib/format.ts';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import type { Statusstufe } from '#lib/status.ts';
	import Zustand from '#lib/komponenten/Zustand.svelte';

	const statusstufen: Record<Schemas['ImportStatus'], Statusstufe> = {
		registriert: 'information',
		importiert: 'normal',
		fehlerhaft: 'kritisch'
	};
	const statustexte: Record<Schemas['ImportStatus'], string> = {
		registriert: 'Registriert',
		importiert: 'Importiert',
		fehlerhaft: 'Fehlerhaft'
	};

	const abfrage = new Abfrage<Schemas['DatenstandAntwort']>();
	let datei = $state<File | null>(null);
	let dateiEingabe = $state<HTMLInputElement | null>(null);
	let zieht = $state(false);
	let verarbeitet = $state(false);
	let fehler = $state<string | null>(null);
	let warnung = $state<string | null>(null);
	let rueckmeldung = $state<string | null>(null);

	function laden(): void {
		void abfrage.laden(() => apiGet('/api/datenstand'));
	}

	function dateiWaehlen(auswahl: FileList | null): void {
		fehler = null;
		warnung = null;
		rueckmeldung = null;
		datei = auswahl && auswahl.length > 0 ? auswahl[0] : null;
	}

	function dateiEntfernen(): void {
		dateiWaehlen(null);
		if (dateiEingabe) dateiEingabe.value = '';
	}

	function ueberAblage(ereignis: DragEvent): void {
		ereignis.preventDefault();
		zieht = true;
	}

	function verlaesstAblage(): void {
		zieht = false;
	}

	function ablegen(ereignis: DragEvent): void {
		ereignis.preventDefault();
		zieht = false;
		dateiWaehlen(ereignis.dataTransfer?.files ?? null);
	}

	async function hochladenUndVerarbeiten(): Promise<void> {
		if (!datei) return;
		verarbeitet = true;
		fehler = null;
		warnung = null;
		rueckmeldung = null;
		try {
			const formulardaten = new FormData();
			formulardaten.append('datei', datei);
			const hochgeladen = await apiUpload('/api/importlaeufe/hochladen', formulardaten);
			const e = await apiPost('/api/importlaeufe/eingang-verarbeiten');
			const alarme = e.alarme
				? ` Alarme: ${ganzzahl(e.alarme.neu)} neu, ${ganzzahl(e.alarme.aktualisiert)} aktualisiert.`
				: '';
			// Nur die hochgeladene Datei bewerten; `neu` umfasst das ganze Eingangsverzeichnis.
			const lauf = e.neu.find((l) => l.dateiname === hochgeladen.dateiname);
			if (!lauf) {
				rueckmeldung = `„${hochgeladen.dateiname}“ war bereits bekannt; der Inhalt wurde nicht erneut übernommen.${alarme}`;
			} else if (lauf.status === 'fehlerhaft') {
				warnung = `„${hochgeladen.dateiname}“ ist fehlerhaft: ${ganzzahl(lauf.anzahl_fehler)} Zeilen konnten nicht ausgewertet werden.`;
			} else {
				rueckmeldung = `„${hochgeladen.dateiname}“ übernommen: ${ganzzahl(lauf.anzahl_zeilen)} Datenzeilen, ${ganzzahl(lauf.anzahl_neu)} neu, ${ganzzahl(lauf.anzahl_duplikate)} Duplikate, ${ganzzahl(lauf.anzahl_fehler)} Fehler.${alarme}`;
			}
			datei = null;
			if (dateiEingabe) dateiEingabe.value = '';
			laden();
			auswahlLaden(true);
		} catch (f) {
			fehler = fehlertext(f);
		} finally {
			verarbeitet = false;
		}
	}

	onMount(laden);
</script>

<Seitenkopf
	titel="Datenstand"
	beschreibung="Welche Datenwellen sind in der Datenbank, über welchen Zeitraum und mit welchen Grenzwerten?"
/>

<Panel titel="CSV-Datei hochladen">
	<label
		class="ablage"
		class:zieht
		ondragover={ueberAblage}
		ondragleave={verlaesstAblage}
		ondrop={ablegen}
	>
		<input
			bind:this={dateiEingabe}
			class="versteckt"
			type="file"
			accept=".csv,text/csv"
			onchange={(e) => dateiWaehlen(e.currentTarget.files)}
		/>
		{#if datei}
			<span class="dateiname">{datei.name}</span>
			<span class="hilfetext">{ganzzahl(datei.size)} Byte</span>
		{:else}
			<span>CSV-Datei hierher ziehen oder klicken zum Auswählen</span>
			<span class="hilfetext">UTF-8 mit BOM, Semikolon-getrennt, 22 Spalten</span>
		{/if}
	</label>
	<div class="hochladen">
		<button
			class="knopf knopf-primaer"
			onclick={hochladenUndVerarbeiten}
			disabled={verarbeitet || !datei}
		>
			{verarbeitet ? 'Wird hochgeladen …' : 'Hochladen und verarbeiten'}
		</button>
		{#if datei}
			<button class="knopf" onclick={dateiEntfernen} disabled={verarbeitet}>Entfernen</button>
		{/if}
	</div>
</Panel>

{#if rueckmeldung}<p role="status">{rueckmeldung}</p>{/if}
{#if warnung}
	<Hinweis
		art="fehler"
		titel={warnung}
		text="Die betroffenen Zeilen sind unter „Importläufe“ aufgeführt."
	/>
{/if}
{#if fehler}
	<Hinweis
		art="fehler"
		titel={fehler}
		text="Prüfe, ob das Backend läuft, und versuche es dann erneut."
	/>
{/if}

<Zustand
	laedt={abfrage.laedt}
	fehler={abfrage.fehler}
	leer={!abfrage.daten || abfrage.daten.importlaeufe.length === 0}
	leerTitel="Noch keine Daten übernommen"
	leerText="Lade oben eine CSV-Datei hoch und wähle „Hochladen und verarbeiten“."
	erneut={abfrage.erneut}
>
	{#if abfrage.daten}
		{@const d = abfrage.daten}
		<p class="hilfetext">
			{ganzzahl(d.anzahl_schraubfaelle)} Schraubfälle · {ganzzahl(d.anzahl_vorgaenge)} Schraubvorgänge
			· Datenstand {d.version} · Regelwerk {d.regelwerk_version}
		</p>

		<Panel titel="Datenwellen über die Zeit">
			<table class="tabelle">
				<thead>
					<tr>
						<th>Datenwelle (ingestion_batch)</th>
						<th>Rolle</th>
						<th>Erster Zeitpunkt</th>
						<th>Letzter Zeitpunkt</th>
						<th class="zahl">Produktionstage</th>
						<th class="zahl">Produkte</th>
						<th class="zahl">Vorgänge</th>
					</tr>
				</thead>
				<tbody>
					{#each d.batches as b (b.ingestion_batch)}
						<tr>
							<td class="mono">{b.ingestion_batch}</td>
							<td>
								<StatusPill
									stufe={b.ist_historisch ? 'information' : 'normal'}
									text={b.ist_historisch ? 'Historische Referenz' : 'Datenwelle'}
								/>
							</td>
							<td>{zeitpunkt(b.erster_zeitpunkt)}</td>
							<td>{zeitpunkt(b.letzter_zeitpunkt)}</td>
							<td class="zahl">{ganzzahl(b.anzahl_produktionstage)}</td>
							<td class="zahl">{ganzzahl(b.anzahl_produkte)}</td>
							<td class="zahl">{ganzzahl(b.anzahl_vorgaenge)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</Panel>

		<Panel titel="Importläufe">
			<table class="tabelle">
				<thead>
					<tr>
						<th class="zahl">Nr.</th>
						<th>Datei</th>
						<th>Übernommen am</th>
						<th>Datenwelle</th>
						<th class="zahl">Datenzeilen</th>
						<th class="zahl">Neu</th>
						<th class="zahl">Duplikate</th>
						<th class="zahl">Fehler</th>
						<th>Status</th>
						<th>Prüfsumme (SHA-256)</th>
					</tr>
				</thead>
				<tbody>
					{#each d.importlaeufe as lauf (lauf.id)}
						<tr>
							<td class="zahl">{lauf.id}</td>
							<td>{lauf.dateiname}</td>
							<td>{zeitpunkt(lauf.importiert_am)}</td>
							<td class="mono">{lauf.ingestion_batch ?? '–'}</td>
							<td class="zahl">{ganzzahl(lauf.anzahl_zeilen)}</td>
							<td class="zahl">{ganzzahl(lauf.anzahl_neu)}</td>
							<td class="zahl">{ganzzahl(lauf.anzahl_duplikate)}</td>
							<td class="zahl">{ganzzahl(lauf.anzahl_fehler)}</td>
							<td>
								<StatusPill stufe={statusstufen[lauf.status]} text={statustexte[lauf.status]} />
							</td>
							<td class="mono" title={lauf.pruefsumme}>{lauf.pruefsumme.slice(0, 12)}…</td>
						</tr>
					{/each}
				</tbody>
			</table>
			<p class="hilfetext fuss">
				Jede Datei wird über ihre Prüfsumme genau einmal übernommen; Duplikate über product_id +
				screw_point_id + status werden gezählt, nicht doppelt gespeichert.
			</p>
		</Panel>

		<Panel titel="Konfigurationsversionen (Grenzwerte wie geliefert)">
			<table class="tabelle">
				<thead>
					<tr>
						<th>Schraubstelle</th>
						<th>Station / SPS</th>
						<th>Beschreibung</th>
						<th class="zahl">Drehmoment (Nm)</th>
						<th class="zahl">Winkel (°)</th>
						<th>Beobachtet</th>
						<th class="zahl">Vorgänge</th>
					</tr>
				</thead>
				<tbody>
					{#each d.konfigurationen as k (k.konfiguration_id)}
						<tr>
							<td>{k.schraubstelle}</td>
							<td>{k.station} / {k.station_sps}</td>
							<td>{k.beschreibung}</td>
							<td class="zahl">{zahl(k.drehmoment_min, 1)} – {zahl(k.drehmoment_max, 1)}</td>
							<td class="zahl">{zahl(k.winkel_min, 1)} – {zahl(k.winkel_max, 1)}</td>
							<td>{datum(k.erstmals_gesehen)} – {datum(k.zuletzt_gesehen)}</td>
							<td class="zahl">{ganzzahl(k.anzahl_vorgaenge)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</Panel>
	{/if}
</Zustand>

<style>
	.ablage {
		display: grid;
		justify-items: center;
		gap: var(--abstand-1);
		padding: var(--abstand-6);
		border: 1px dashed var(--farbe-rahmen);
		border-radius: var(--radius-panel);
		background: var(--farbe-flaeche-sekundaer);
		text-align: center;
		cursor: pointer;
	}

	.ablage.zieht {
		border-color: var(--farbe-akzent);
		background: var(--farbe-flaeche);
	}

	.dateiname {
		font-weight: 600;
	}

	.versteckt {
		position: absolute;
		width: 1px;
		height: 1px;
		padding: 0;
		margin: -1px;
		overflow: hidden;
		clip: rect(0, 0, 0, 0);
		white-space: nowrap;
		border: 0;
	}

	.hochladen {
		display: flex;
		gap: var(--abstand-2);
		margin-top: var(--abstand-3);
	}

	.fuss {
		margin-top: var(--abstand-3);
	}
</style>
