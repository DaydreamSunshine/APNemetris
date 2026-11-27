<script lang="ts">
	import { onMount } from 'svelte';
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, apiPost, fehlertext, type Schemas } from '#lib/api/client.ts';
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
	let verarbeitet = $state(false);
	let fehler = $state<string | null>(null);
	let rueckmeldung = $state<string | null>(null);

	function laden(): void {
		void abfrage.laden(() => apiGet('/api/datenstand'));
	}

	async function eingangVerarbeiten(): Promise<void> {
		verarbeitet = true;
		fehler = null;
		rueckmeldung = null;
		try {
			const e = await apiPost('/api/importlaeufe/eingang-verarbeiten');
			const alarme = e.alarme
				? ` Alarme: ${ganzzahl(e.alarme.neu)} neu, ${ganzzahl(e.alarme.aktualisiert)} aktualisiert.`
				: '';
			rueckmeldung = `${ganzzahl(e.neu.length)} neue Datei(en) übernommen, ${ganzzahl(e.anzahl_bereits_bekannt)} bereits bekannt.${alarme}`;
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
>
	{#snippet aktionen()}
		<button class="knopf knopf-primaer" onclick={eingangVerarbeiten} disabled={verarbeitet}>
			{verarbeitet ? 'Wird verarbeitet …' : 'Eingang verarbeiten'}
		</button>
	{/snippet}
</Seitenkopf>

{#if rueckmeldung}<p role="status">{rueckmeldung}</p>{/if}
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
	leerText="Lege Dateien in backend/data/eingang ab und wähle „Eingang verarbeiten“."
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
	.fuss {
		margin-top: var(--abstand-3);
	}
</style>
