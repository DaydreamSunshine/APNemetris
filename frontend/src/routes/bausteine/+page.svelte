<script lang="ts">
	import { dezimal, ganzzahl } from '#lib/format.ts';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Kennzahl from '#lib/komponenten/Kennzahl.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
</script>

<Seitenkopf
	titel="Bausteine"
	beschreibung="Referenz der vorhandenen Oberflächenbausteine. Alle Werte auf dieser Seite sind Beispielwerte."
/>

<Panel titel="Kennzahl">
	<div class="raster">
		<Kennzahl
			bezeichnung="FTTQ (Beispiel)"
			wert={dezimal(97.66)}
			einheit="%"
			zeitraum="15.–20.09."
			fallzahl="{ganzzahl(1258)} Schraubfälle"
			referenz="Referenz August: {dezimal(97.87)} %"
		/>
	</div>
</Panel>

<Panel titel="Statusstufen">
	<div class="reihe">
		<StatusPill stufe="normal" />
		<StatusPill stufe="information" />
		<StatusPill stufe="warnung" />
		<StatusPill stufe="kritisch" />
		<StatusPill stufe="unbekannt" />
	</div>
</Panel>

<Panel titel="Panel mit Titelleiste" hervorgehoben>
	<p>Orange Titelleiste nur für besonders wichtige Bereiche; Text darauf immer dunkel.</p>
</Panel>

<Panel titel="Buttons">
	<div class="reihe">
		<button class="knopf knopf-primaer">Primäraktion</button>
		<button class="knopf">Sekundäraktion</button>
		<button class="knopf knopf-gefahr">Gefährliche Aktion</button>
		<button class="knopf" disabled>Deaktiviert</button>
	</div>
</Panel>

<Panel titel="Lade-, Leer- und Fehlerzustand">
	<div class="stapel">
		<Hinweis art="laden" titel="Daten werden geladen" />
		<Hinweis
			art="leer"
			titel="Keine Daten für diese Auswahl"
			text="Für den gewählten Zeitraum liegen keine Schraubfälle vor."
		/>
		<Hinweis
			art="fehler"
			titel="Die Daten konnten nicht geladen werden."
			text="Prüfe, ob das Backend läuft, und versuche es dann erneut."
		/>
	</div>
</Panel>

<style>
	.raster {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
		gap: var(--abstand-4);
	}

	.reihe {
		display: flex;
		flex-wrap: wrap;
		gap: var(--abstand-2);
	}

	.stapel {
		display: grid;
		gap: var(--abstand-3);
	}
</style>
