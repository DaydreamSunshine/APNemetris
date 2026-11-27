<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, type Schemas } from '#lib/api/client.ts';
	import { analysefilter, filterQuery } from '#lib/filter.svelte.ts';
	import Filterleiste from '#lib/komponenten/Filterleiste.svelte';
	import Gruppentabelle from '#lib/komponenten/Gruppentabelle.svelte';
	import Kontextzeile from '#lib/komponenten/Kontextzeile.svelte';
	import Modustabelle from '#lib/komponenten/Modustabelle.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Prozesswerte from '#lib/komponenten/Prozesswerte.svelte';
	import Schraubfalltabelle from '#lib/komponenten/Schraubfalltabelle.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';

	type Pfad =
		'/api/schraubstellen' | '/api/prozessgruppen' | '/api/varianten' | '/api/werkstuecktraeger';
	type Dimension = 'schraubstelle' | 'prozessgruppe' | 'produktvariante' | 'werkstuecktraeger';

	interface Props {
		titel: string;
		beschreibung: string;
		pfad: Pfad;
		dimension: Dimension;
		kennungTitel: string;
		filterDimensionen?: Dimension[];
	}

	let {
		titel,
		beschreibung,
		pfad,
		dimension,
		kennungTitel,
		filterDimensionen = []
	}: Props = $props();

	const abfrage = new Abfrage<Schemas['GruppenAntwort']>();
	let ausgewaehlt = $state<string | null>(null);

	$effect(() => {
		const query = filterQuery();
		void abfrage.laden(() => apiGet(pfad, { query }));
	});

	function zeitverlaufOeffnen(kennung: string): void {
		analysefilter.schraubstelle = kennung;
		void goto(resolve('/zeitverlauf'));
	}

	function drilldown(z: Schemas['Gruppenzeile']) {
		return { ...filterQuery(true), [dimension]: z.kennung };
	}
</script>

<Seitenkopf {titel} {beschreibung} />
<Filterleiste dimensionen={filterDimensionen} />

<Panel titel="Vergleich je {kennungTitel}">
	<Zustand
		laedt={abfrage.laedt}
		fehler={abfrage.fehler}
		leer={!abfrage.daten || abfrage.daten.gruppen.length === 0}
		erneut={abfrage.erneut}
	>
		{#if abfrage.daten}
			<div class="kopf">
				<Kontextzeile kontext={abfrage.daten.kontext} />
				{#each abfrage.daten.hinweise as hinweis (hinweis)}
					<p class="hilfetext">ⓘ {hinweis}</p>
				{/each}
			</div>
			<Gruppentabelle
				gruppen={abfrage.daten.gruppen}
				{kennungTitel}
				{ausgewaehlt}
				onauswahl={(k: string) => (ausgewaehlt = ausgewaehlt === k ? null : k)}
				{detail}
			/>
		{/if}
	</Zustand>
</Panel>

{#snippet detail(z: Schemas['Gruppenzeile'])}
	<div class="detail">
		<div class="detailkopf">
			<strong>{kennungTitel} {z.kennung} · {z.bezeichnung}</strong>
			<span class="aktionen">
				{#if dimension === 'schraubstelle'}
					<button class="knopf" onclick={() => zeitverlaufOeffnen(z.kennung)}>
						Zeitverlauf öffnen
					</button>
				{/if}
				<button class="knopf" onclick={() => (ausgewaehlt = null)}>Schließen</button>
			</span>
		</div>
		<div class="detailinhalt">
			<p class="hilfetext">{z.status_begruendung}</p>
			{#if dimension === 'schraubstelle'}
				<h4>Prozesswerte und Grenzwerte</h4>
				<Prozesswerte drehmoment={z.drehmoment} winkel={z.winkel} grenzwerte={z.grenzwerte} />
			{/if}
			<h4>Fehler</h4>
			<Modustabelle modi={z.modi} />
			<h4>Erstversuche (Drilldown)</h4>
			<Schraubfalltabelle filter={drilldown(z)} />
		</div>
	</div>
{/snippet}

<style>
	.kopf {
		display: grid;
		gap: var(--abstand-1);
		margin-bottom: var(--abstand-3);
	}

	.detail {
		display: block;
	}

	.detailinhalt {
		display: grid;
		gap: var(--abstand-3);
		padding-top: var(--abstand-3);
	}

	.detailkopf {
		position: sticky;
		top: 0;
		z-index: 2;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--abstand-3);
		flex-wrap: wrap;
		padding: var(--abstand-2) var(--abstand-4);
		margin: calc(-1 * var(--abstand-3)) calc(-1 * var(--abstand-4)) 0;
		background: var(--farbe-flaeche-sekundaer);
		border-bottom: 1px solid var(--farbe-rahmen);
	}

	.aktionen {
		display: flex;
		gap: var(--abstand-2);
	}

	h4 {
		margin: var(--abstand-2) 0 0;
		font: 600 15px/1.3 var(--schrift);
	}
</style>
