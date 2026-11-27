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

	const auswahl = $derived(abfrage.daten?.gruppen.find((g) => g.kennung === ausgewaehlt) ?? null);
	const drilldown = $derived(
		auswahl ? { ...filterQuery(true), [dimension]: auswahl.kennung } : null
	);

	function zeitverlaufOeffnen(kennung: string): void {
		analysefilter.schraubstelle = kennung;
		void goto(resolve('/zeitverlauf'));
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
			/>
		{/if}
	</Zustand>
</Panel>

{#if auswahl}
	<Panel titel="{kennungTitel} {auswahl.kennung} · {auswahl.bezeichnung}" hervorgehoben>
		{#snippet aktionen()}
			{#if dimension === 'schraubstelle'}
				<button class="knopf" onclick={() => zeitverlaufOeffnen(auswahl.kennung)}>
					Zeitverlauf öffnen
				</button>
			{/if}
			<button class="knopf" onclick={() => (ausgewaehlt = null)}>Schließen</button>
		{/snippet}
		<div class="detail">
			<p>{auswahl.status_begruendung}</p>
			{#if dimension === 'schraubstelle'}
				<h4>Prozesswerte und Grenzwerte</h4>
				<Prozesswerte
					drehmoment={auswahl.drehmoment}
					winkel={auswahl.winkel}
					grenzwerte={auswahl.grenzwerte}
				/>
			{/if}
			<h4>Fehlermodi</h4>
			<Modustabelle modi={auswahl.modi} />
			<h4>Erstversuche (Drilldown)</h4>
			{#if drilldown}
				<Schraubfalltabelle filter={drilldown} />
			{/if}
		</div>
	</Panel>
{/if}

<style>
	.kopf {
		display: grid;
		gap: var(--abstand-1);
		margin-bottom: var(--abstand-3);
	}

	.detail {
		display: grid;
		gap: var(--abstand-3);
	}

	h4 {
		margin: var(--abstand-2) 0 0;
		font: 600 15px/1.3 var(--schrift);
	}
</style>
