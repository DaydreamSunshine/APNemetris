<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, apiPatch, fehlertext, type Schemas } from '#lib/api/client.ts';
	import { analysefilter, filterZuruecksetzen } from '#lib/filter.svelte.ts';
	import { ganzzahl, wertMitEinheit, zahl, zeitpunkt } from '#lib/format.ts';
	import Befundtext from '#lib/komponenten/Befundtext.svelte';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';
	import { alarmstatusText, kontextTypText, schweregradStufe } from '#lib/status.ts';
	import type { PageProps } from './$types';

	let { params }: PageProps = $props();

	type Status = Schemas['AlarmStatus'];
	const abfrage = new Abfrage<Schemas['AlarmLesen']>();
	let neuerStatus = $state<Status>('offen');
	let speichert = $state(false);
	let speicherfehler = $state<string | null>(null);

	$effect(() => {
		const id = Number(params.id);
		void abfrage.laden(async () => {
			const alarm = await apiGet('/api/alarme/{alarm_id}', { pfad: { alarm_id: id } });
			neuerStatus = alarm.status;
			return alarm;
		});
	});

	async function statusSpeichern(): Promise<void> {
		if (!abfrage.daten) return;
		speichert = true;
		speicherfehler = null;
		try {
			abfrage.daten = await apiPatch('/api/alarme/{alarm_id}', {
				pfad: { alarm_id: abfrage.daten.id },
				inhalt: { status: neuerStatus }
			});
		} catch (f) {
			speicherfehler = fehlertext(f);
		} finally {
			speichert = false;
		}
	}

	/** Öffnet die passende Analyse mit dem Kontext des Alarms. */
	function analyseOeffnen(a: Schemas['AlarmLesen']): void {
		filterZuruecksetzen();
		analysefilter.von = a.beginn.slice(0, 10);
		if (a.ende) analysefilter.bis = a.ende.slice(0, 10);
		analysefilter.basis = a.fenster.startsWith('anfrage:') ? 'gesamt' : 'vorher';
		const kennung = a.kontext_bezeichnung.split(' ').slice(-1)[0] ?? '';
		if (a.kontext_typ === 'schraubstelle') {
			analysefilter.schraubstelle = kennung;
			void goto(resolve('/zeitverlauf'));
		} else if (a.kontext_typ === 'prozessgruppe') {
			void goto(resolve('/prozessgruppen'));
		} else if (a.kontext_typ === 'produktvariante') {
			void goto(resolve('/varianten'));
		} else if (a.kontext_typ === 'werkstuecktraeger') {
			void goto(resolve('/werkstuecktraeger'));
		} else {
			void goto(resolve('/'));
		}
	}
</script>

<Seitenkopf
	titel={abfrage.daten?.titel ?? `Alarm ${params.id}`}
	beschreibung="Referenz, Evidenz und Begründung des Alarms – Beobachtung und Interpretation getrennt."
>
	{#snippet aktionen()}
		<a class="knopf" href={resolve('/alarme')}>Zur Alarmübersicht</a>
	{/snippet}
</Seitenkopf>

<Zustand
	laedt={abfrage.laedt}
	fehler={abfrage.fehler}
	leer={!abfrage.daten}
	leerTitel="Alarm nicht gefunden"
	erneut={abfrage.erneut}
>
	{#if abfrage.daten}
		{@const a = abfrage.daten}
		<div class="raster">
			<Panel titel="Kennwerte">
				<dl class="werte">
					<div>
						<dt>Schweregrad</dt>
						<dd><StatusPill stufe={schweregradStufe[a.schweregrad]} text={a.schweregrad} /></dd>
					</div>
					<div>
						<dt>Status</dt>
						<dd>{alarmstatusText[a.status]}</dd>
					</div>
					<div>
						<dt>Erkannt am</dt>
						<dd>{zeitpunkt(a.erkannt_am)}</dd>
					</div>
					<div>
						<dt>Ersterkennung</dt>
						<dd>{zeitpunkt(a.beginn)}</dd>
					</div>
					<div>
						<dt>Zuletzt aktualisiert</dt>
						<dd>{a.ende ? zeitpunkt(a.ende) : '–'}</dd>
					</div>
					<div>
						<dt>Kontext</dt>
						<dd>
							{a.kontext_bezeichnung}
							<span class="hilfetext">({kontextTypText[a.kontext_typ] ?? a.kontext_typ})</span>
						</dd>
					</div>
					{#if a.betroffene.length}
						<div>
							<dt>Betroffene Schraubstellen</dt>
							<dd>{a.betroffene.join(', ')}</dd>
						</div>
					{/if}
					<div>
						<dt>Kennzahl</dt>
						<dd class="mono">{a.kennzahl}</dd>
					</div>
					<div>
						<dt>Aktueller Wert</dt>
						<dd class="zahl">{wertMitEinheit(a.aktueller_wert, a.einheit)}</dd>
					</div>
					<div>
						<dt>Referenzwert</dt>
						<dd class="zahl">{wertMitEinheit(a.referenzwert, a.einheit)}</dd>
					</div>
					<div>
						<dt>Fallzahl</dt>
						<dd class="zahl">
							{ganzzahl(a.fallzahl)}{#if a.referenz_fallzahl !== null}
								· Referenz {ganzzahl(a.referenz_fallzahl)}{/if}
						</dd>
					</div>
					{#if a.pruefgroesse !== null}
						<div>
							<dt>Prüfgröße z</dt>
							<dd class="zahl">{zahl(a.pruefgroesse)}</dd>
						</div>
					{/if}
					<div>
						<dt>Regel / Regelwerk</dt>
						<dd class="mono">{a.regel_id} · v{a.regelwerk_version}</dd>
					</div>
				</dl>
			</Panel>

			<Panel titel="Bearbeitung">
				<div class="bearbeitung">
					<label>
						<span>Status</span>
						<select bind:value={neuerStatus}>
							{#each Object.entries(alarmstatusText) as [wert, text] (wert)}
								<option value={wert}>{text}</option>
							{/each}
						</select>
					</label>
					<button
						class="knopf knopf-primaer"
						onclick={statusSpeichern}
						disabled={speichert || neuerStatus === a.status}
					>
						{speichert ? 'Wird gespeichert …' : 'Status speichern'}
					</button>
					{#if speicherfehler}
						<Hinweis art="fehler" titel={speicherfehler} text="Erneut versuchen." />
					{/if}
					<button class="knopf" onclick={() => analyseOeffnen(a)}>Zugehörige Analyse öffnen</button>
					<p class="hilfetext">
						Öffnet die Analyse mit dem Zeitraum der Ersterkennung und Vergleichsbasis „Alles davor“,
						wie bei der Erkennung.
					</p>
				</div>
			</Panel>
		</div>

		<Panel titel="Befund">
			<Befundtext
				beobachtung={a.beobachtung}
				interpretation={a.interpretation}
				einflussfaktoren={a.moegliche_einflussfaktoren}
				begruendung={a.begruendung}
			/>
		</Panel>
	{/if}
</Zustand>

<style>
	.raster {
		display: grid;
		grid-template-columns: minmax(0, 2fr) minmax(280px, 1fr);
		gap: var(--abstand-4);
	}

	.werte {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: var(--abstand-3) var(--abstand-5);
		margin: 0;
	}

	dt {
		color: var(--farbe-dunkelgrau);
		font: var(--text-hilfe);
	}

	dd {
		margin: 0;
		font-weight: 600;
	}

	.zahl {
		font-variant-numeric: tabular-nums;
	}

	.bearbeitung {
		display: grid;
		gap: var(--abstand-3);
		justify-items: start;
	}

	label {
		display: grid;
		gap: var(--abstand-1);
		font: var(--text-hilfe);
		color: var(--farbe-dunkelgrau);
	}

	select {
		height: 32px;
		min-width: 180px;
		padding: 0 var(--abstand-2);
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-eingabe);
		background: var(--farbe-flaeche);
		font: var(--text-tabelle);
	}

	@media (max-width: 1000px) {
		.raster {
			grid-template-columns: 1fr;
		}
	}
</style>
