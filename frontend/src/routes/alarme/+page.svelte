<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, apiPost, fehlertext, type Schemas } from '#lib/api/client.ts';
	import { ganzzahl, wertMitEinheit, zeitpunkt, zeitraum } from '#lib/format.ts';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';
	import {
		alarmstatusText,
		kontextTypText,
		schweregradStufe,
		schweregrade,
		type Schweregrad
	} from '#lib/status.ts';

	type Status = Schemas['AlarmStatus'];

	const abfrage = new Abfrage<Schemas['AlarmLesen'][]>();
	let schweregrad = $state<Schweregrad | ''>('');
	let status = $state<Status | ''>('');
	let fenster = $state('');
	let auswertung = $state<'bereit' | 'laeuft'>('bereit');
	let rueckmeldung = $state<string | null>(null);
	let auswertungsfehler = $state<string | null>(null);

	function laden(): void {
		const query = {
			schweregrad: schweregrad || undefined,
			status: status || undefined,
			fenster: fenster || undefined
		};
		void abfrage.laden(() => apiGet('/api/alarme', { query }));
	}

	$effect(laden);

	// Fensterliste aus den Alarmen selbst (ohne Filter wäre sie unvollständig, daher gemerkt).
	let bekannteFenster = $state<string[]>([]);
	$effect(() => {
		const neu = (abfrage.daten ?? []).map((a) => a.fenster);
		const alle = [...new Set([...bekannteFenster, ...neu])].sort();
		if (alle.length !== bekannteFenster.length) bekannteFenster = alle;
	});

	async function auswerten(): Promise<void> {
		auswertung = 'laeuft';
		rueckmeldung = null;
		auswertungsfehler = null;
		try {
			const e = await apiPost('/api/alarme/auswerten');
			rueckmeldung = `Regelwerk ${e.regelwerk_version}: ${ganzzahl(e.neu)} neu, ${ganzzahl(e.aktualisiert)} aktualisiert, ${ganzzahl(e.unveraendert)} unverändert (${e.fenster.length} Datenwellen).`;
			laden();
		} catch (f) {
			auswertungsfehler = fehlertext(f);
		} finally {
			auswertung = 'bereit';
		}
	}

	const filterAktiv = $derived(schweregrad !== '' || status !== '' || fenster !== '');
</script>

<Seitenkopf
	titel="Alarmübersicht"
	beschreibung="Welche persistenten Alarme liegen vor? Gebündelt je Regel, Kontext und Datenwelle."
>
	{#snippet aktionen()}
		<button class="knopf knopf-primaer" onclick={auswerten} disabled={auswertung === 'laeuft'}>
			{auswertung === 'laeuft' ? 'Wird ausgewertet …' : 'Alarme neu auswerten'}
		</button>
	{/snippet}
</Seitenkopf>

{#if rueckmeldung}<p role="status">{rueckmeldung}</p>{/if}
{#if auswertungsfehler}
	<Hinweis art="fehler" titel={auswertungsfehler} text="Backend prüfen und erneut versuchen." />
{/if}

<section class="filterleiste" aria-label="Alarmfilter">
	<label>
		<span>Schweregrad</span>
		<select bind:value={schweregrad}>
			<option value="">Alle</option>
			{#each schweregrade as g (g)}<option value={g}>{g}</option>{/each}
		</select>
	</label>
	<label>
		<span>Status</span>
		<select bind:value={status}>
			<option value="">Alle</option>
			{#each Object.entries(alarmstatusText) as [wert, text] (wert)}
				<option value={wert}>{text}</option>
			{/each}
		</select>
	</label>
	<label>
		<span>Datenwelle</span>
		<select bind:value={fenster}>
			<option value="">Alle</option>
			{#each bekannteFenster as f (f)}<option value={f}>{f}</option>{/each}
		</select>
	</label>
	<button
		class="knopf"
		disabled={!filterAktiv}
		onclick={() => {
			schweregrad = '';
			status = '';
			fenster = '';
		}}
	>
		Filter zurücksetzen
	</button>
</section>

<Panel titel="Alarme">
	<Zustand
		laedt={abfrage.laedt}
		fehler={abfrage.fehler}
		leer={!abfrage.daten || abfrage.daten.length === 0}
		leerTitel={filterAktiv ? 'Keine Alarme für diese Filter' : 'Noch keine Alarme'}
		leerText="Alarme entstehen beim Import einer Datenwelle oder über „Alarme neu auswerten“."
		erneut={abfrage.erneut}
	>
		<div class="scroll">
			<table class="tabelle">
				<thead>
					<tr>
						<th>Schweregrad</th>
						<th>Titel</th>
						<th>Status</th>
						<th>Erkannt am</th>
						<th>Datenwelle / Zeitraum</th>
						<th>Kontext</th>
						<th>Kennzahl</th>
						<th class="zahl">Aktuell</th>
						<th class="zahl">Referenz</th>
						<th class="zahl">Fallzahl</th>
					</tr>
				</thead>
				<tbody>
					{#each abfrage.daten ?? [] as a (a.id)}
						<tr
							class="waehlbar"
							onclick={() => goto(resolve('/alarme/[id]', { id: String(a.id) }))}
						>
							<td><StatusPill stufe={schweregradStufe[a.schweregrad]} text={a.schweregrad} /></td>
							<td class="titel">
								<a href={resolve('/alarme/[id]', { id: String(a.id) })}>{a.titel}</a>
								<span class="hilfetext mono">{a.regel_id}</span>
							</td>
							<td>{alarmstatusText[a.status]}</td>
							<td>{zeitpunkt(a.erkannt_am)}</td>
							<td>
								<span class="mono">{a.fenster}</span><br />
								<span class="hilfetext">{zeitraum(a.beginn, a.ende)}</span>
							</td>
							<td>{kontextTypText[a.kontext_typ] ?? a.kontext_typ}</td>
							<td class="mono">{a.kennzahl}</td>
							<td class="zahl">{wertMitEinheit(a.aktueller_wert, a.einheit)}</td>
							<td class="zahl">{wertMitEinheit(a.referenzwert, a.einheit)}</td>
							<td class="zahl">{ganzzahl(a.fallzahl)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="hilfetext fuss">
			{ganzzahl(abfrage.daten?.length ?? 0)} Alarme · sortiert nach Schweregrad, dann neueste Welle zuerst.
		</p>
	</Zustand>
</Panel>

<style>
	.filterleiste {
		display: flex;
		flex-wrap: wrap;
		align-items: flex-end;
		gap: var(--abstand-3);
		padding: var(--abstand-3) var(--abstand-4);
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-panel);
		background: var(--farbe-flaeche-sekundaer);
	}

	label {
		display: grid;
		gap: var(--abstand-1);
		font: var(--text-hilfe);
		color: var(--farbe-dunkelgrau);
	}

	select {
		height: 32px;
		min-width: 160px;
		padding: 0 var(--abstand-2);
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-eingabe);
		background: var(--farbe-flaeche);
		font: var(--text-tabelle);
	}

	.scroll {
		overflow-x: auto;
	}

	.titel {
		display: grid;
		max-width: 460px;
		white-space: normal;
	}

	tr.waehlbar {
		cursor: pointer;
	}

	.fuss {
		margin-top: var(--abstand-2);
	}
</style>
