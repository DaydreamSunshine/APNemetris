<script lang="ts">
	import { onMount } from 'svelte';
	import { auswahl, auswahlLaden } from '#lib/auswahl.svelte.ts';
	import {
		analysefilter,
		basisText,
		filterZuruecksetzen,
		istAktiv,
		type Basis
	} from '#lib/filter.svelte.ts';

	type Dimensionsfilter =
		'schraubstelle' | 'prozessgruppe' | 'produktvariante' | 'werkstuecktraeger';

	interface Props {
		/** Welche Dimensionsfilter diese Seite anbietet. */
		dimensionen?: Dimensionsfilter[];
		mitBasis?: boolean;
	}

	let { dimensionen = [], mitBasis = true }: Props = $props();

	const dimensionText: Record<Dimensionsfilter, string> = {
		schraubstelle: 'Schraubstelle',
		prozessgruppe: 'Prozessgruppe (Station)',
		produktvariante: 'Variante',
		werkstuecktraeger: 'Werkstückträger'
	};

	const basen: Basis[] = ['gesamt', 'rest', 'vorher', 'historisch'];

	function werte(dimension: Dimensionsfilter): string[] {
		const a = auswahl.daten;
		if (!a) return [];
		return {
			schraubstelle: a.schraubstellen,
			prozessgruppe: a.prozessgruppen,
			produktvariante: a.produktvarianten,
			werkstuecktraeger: a.werkstuecktraeger
		}[dimension];
	}

	function welleWaehlen(wert: string): void {
		analysefilter.batch = wert;
		// Für eine Welle ist „alles davor" die naheliegende Referenz.
		if (wert && analysefilter.basis === 'gesamt') analysefilter.basis = 'vorher';
	}

	onMount(() => auswahlLaden());
</script>

<section class="filterleiste" aria-label="Analysekontext">
	<label>
		<span>Datenwelle</span>
		<select value={analysefilter.batch} onchange={(e) => welleWaehlen(e.currentTarget.value)}>
			<option value="">Alle Wellen</option>
			{#each auswahl.daten?.batches ?? [] as batch (batch)}
				<option value={batch}>{batch}</option>
			{/each}
		</select>
	</label>
	<label>
		<span>Von</span>
		<input
			type="date"
			bind:value={analysefilter.von}
			min={auswahl.daten?.erster_tag ?? undefined}
			max={auswahl.daten?.letzter_tag ?? undefined}
		/>
	</label>
	<label>
		<span>Bis</span>
		<input
			type="date"
			bind:value={analysefilter.bis}
			min={auswahl.daten?.erster_tag ?? undefined}
			max={auswahl.daten?.letzter_tag ?? undefined}
		/>
	</label>
	{#each dimensionen as dimension (dimension)}
		<label>
			<span>{dimensionText[dimension]}</span>
			<select bind:value={analysefilter[dimension]}>
				<option value="">Alle</option>
				{#each werte(dimension) as wert (wert)}
					<option value={wert}>{wert}</option>
				{/each}
			</select>
		</label>
	{/each}
	{#if mitBasis}
		<label>
			<span>Vergleichsbasis (Referenz)</span>
			<select bind:value={analysefilter.basis}>
				{#each basen as basis (basis)}
					<option value={basis}>{basisText[basis]}</option>
				{/each}
			</select>
		</label>
	{/if}
	<button class="knopf" onclick={filterZuruecksetzen} disabled={!istAktiv()}>
		Filter zurücksetzen
	</button>
</section>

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

	select,
	input {
		height: 32px;
		min-width: 140px;
		padding: 0 var(--abstand-2);
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-eingabe);
		background: var(--farbe-flaeche);
		color: var(--farbe-dunkel);
		font: var(--text-tabelle);
	}
</style>
