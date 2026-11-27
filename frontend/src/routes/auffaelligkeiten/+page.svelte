<script lang="ts">
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, type Schemas } from '#lib/api/client.ts';
	import { filterQuery } from '#lib/filter.svelte.ts';
	import { ganzzahl, wertMitEinheit, zahl, zeitraum } from '#lib/format.ts';
	import Befundtext from '#lib/komponenten/Befundtext.svelte';
	import Filterleiste from '#lib/komponenten/Filterleiste.svelte';
	import Kontextzeile from '#lib/komponenten/Kontextzeile.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';
	import { schweregradStufe, schweregrade, type Schweregrad } from '#lib/status.ts';

	const abfrage = new Abfrage<Schemas['AuffaelligkeitenAntwort']>();
	let schweregrad = $state<Schweregrad | ''>('');

	$effect(() => {
		const query = { ...filterQuery(), schweregrad: schweregrad || undefined };
		void abfrage.laden(() => apiGet('/api/auffaelligkeiten', { query }));
	});

	const d = $derived(abfrage.daten);
</script>

<Seitenkopf
	titel="Auffälligkeiten"
	beschreibung="Was meldet der feste Regelkatalog für das gewählte Fenster – live berechnet, nicht gespeichert?"
/>

<Filterleiste
	dimensionen={['schraubstelle', 'prozessgruppe', 'produktvariante', 'werkstuecktraeger']}
/>

<Panel titel="Treffer des Regelkatalogs">
	{#snippet aktionen()}
		<div class="schweregradfilter" role="group" aria-label="Nach Schweregrad filtern">
			<button class="knopf" aria-pressed={schweregrad === ''} onclick={() => (schweregrad = '')}>
				Alle
			</button>
			{#each schweregrade.filter((g) => g !== 'Normal') as g (g)}
				<button class="knopf" aria-pressed={schweregrad === g} onclick={() => (schweregrad = g)}>
					{g}
					{#if d}<span class="anzahl">{ganzzahl(d.anzahl_je_schweregrad[g] ?? 0)}</span>{/if}
				</button>
			{/each}
		</div>
	{/snippet}
	<Zustand
		laedt={abfrage.laedt}
		fehler={abfrage.fehler}
		leer={!d || d.auffaelligkeiten.length === 0}
		leerTitel="Keine Auffälligkeiten im gewählten Kontext"
		leerText="Für Veränderungen eine Datenwelle mit Vergleichsbasis „Alles davor“ wählen."
		erneut={abfrage.erneut}
	>
		{#if d}
			<Kontextzeile kontext={d.kontext} />
			<ul class="liste">
				{#each d.auffaelligkeiten as a (a.id)}
					<li>
						<details>
							<summary>
								<StatusPill stufe={schweregradStufe[a.schweregrad]} text={a.schweregrad} />
								<span class="titel">{a.titel}</span>
								<span class="mono regel">{a.regel_id}</span>
								<span class="werte">
									{wertMitEinheit(a.aktueller_wert, a.einheit)}
									{#if a.referenzwert !== null}· Ref. {wertMitEinheit(
											a.referenzwert,
											a.einheit
										)}{/if}
									· n = {ganzzahl(a.fallzahl)}
									{#if a.pruefgroesse !== null}· z = {zahl(a.pruefgroesse)}{/if}
								</span>
							</summary>
							<div class="inhalt">
								<p class="hilfetext">
									Zeitraum {zeitraum(a.beginn, a.ende)} · Kontext {a.kontext_bezeichnung}
									{#if a.betroffene.length}· betroffen: {a.betroffene.join(', ')}{/if}
								</p>
								<Befundtext
									beobachtung={a.beobachtung}
									interpretation={a.interpretation}
									einflussfaktoren={a.moegliche_einflussfaktoren}
									begruendung={a.begruendung}
								/>
							</div>
						</details>
					</li>
				{/each}
			</ul>
			<p class="hilfetext">
				Gleichgerichtete Treffer an mehreren Stellen einer Station sind gebündelt. Persistente
				Alarme entstehen beim Import je Datenwelle (siehe Alarme).
			</p>
		{/if}
	</Zustand>
</Panel>

<style>
	.schweregradfilter {
		display: flex;
		gap: var(--abstand-1);
	}

	.knopf[aria-pressed='true'] {
		border-color: var(--farbe-akzent);
		box-shadow: inset 0 -3px 0 var(--farbe-akzent);
	}

	.anzahl {
		font-variant-numeric: tabular-nums;
		color: var(--farbe-dunkelgrau);
	}

	.liste {
		display: grid;
		gap: var(--abstand-2);
		margin: var(--abstand-3) 0;
		padding: 0;
		list-style: none;
	}

	details {
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-panel);
	}

	summary {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--abstand-3);
		padding: var(--abstand-2) var(--abstand-3);
		cursor: pointer;
	}

	details[open] summary {
		border-bottom: 1px solid var(--farbe-rahmen);
		background: var(--farbe-flaeche-sekundaer);
	}

	.titel {
		flex: 1;
		font-weight: 600;
	}

	.regel {
		color: var(--farbe-mittelgrau);
	}

	.werte {
		font: var(--text-tabelle);
		font-variant-numeric: tabular-nums;
		color: var(--farbe-dunkelgrau);
	}

	.inhalt {
		display: grid;
		gap: var(--abstand-3);
		padding: var(--abstand-3);
	}
</style>
