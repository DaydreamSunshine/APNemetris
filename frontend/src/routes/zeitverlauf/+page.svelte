<script lang="ts">
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, type Schemas } from '#lib/api/client.ts';
	import { analysefilter, filterQuery } from '#lib/filter.svelte.ts';
	import { dezimal, prozent, zahl, zeitraum } from '#lib/format.ts';
	import Filterleiste from '#lib/komponenten/Filterleiste.svelte';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Kontextzeile from '#lib/komponenten/Kontextzeile.svelte';
	import Liniendiagramm, {
		type Diagrammpunkt,
		type Hilfslinie
	} from '#lib/komponenten/Liniendiagramm.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';

	type Kennzahl = Schemas['Kennzahl'];
	type Punkt = Schemas['Verlaufspunkt'];

	const kennzahlText: Record<Kennzahl, string> = {
		nok_rate: 'NOK-Rate',
		fttq: 'FTTQ',
		nacharbeitsquote: 'Nacharbeitsquote',
		ueberlaufquote: 'Überlaufquote'
	};

	let intervall = $state<Schemas['Intervall']>('woche');
	let kennzahl = $state<Kennzahl>('nok_rate');
	const verlauf = new Abfrage<Schemas['VerlaufAntwort']>();

	$effect(() => {
		const query = { ...filterQuery(), intervall };
		void verlauf.laden(() => apiGet('/api/verlauf', { query }));
	});

	const d = $derived(verlauf.daten);
	const bereich = $derived(d ? zeitraum(d.kontext.zeitraum.von, d.kontext.zeitraum.bis) : '');

	const kennzahlPunkte = $derived<Diagrammpunkt[]>(
		(d?.punkte ?? []).map((p) => ({
			bezeichnung: p.bezeichnung,
			wert: p[kennzahl] === null ? null : (p[kennzahl] as number) * 100,
			fallzahl: p.fallzahl
		}))
	);

	function median(werte: number[]): number | null {
		if (werte.length === 0) return null;
		const sortiert = [...werte].sort((a, b) => a - b);
		const mitte = Math.floor(sortiert.length / 2);
		return sortiert.length % 2 ? sortiert[mitte] : (sortiert[mitte - 1] + sortiert[mitte]) / 2;
	}

	const kennzahlMedian = $derived<number | null>(
		median(
			(d?.punkte ?? [])
				.map((p) => (p[kennzahl] === null ? null : (p[kennzahl] as number) * 100))
				.filter((w): w is number => w !== null)
		)
	);

	const kennzahlLinien = $derived<Hilfslinie[]>([
		...(d && d.referenz[kennzahl] !== null
			? [
					{
						wert: (d.referenz[kennzahl] as number) * 100,
						text: `Referenz ${prozent(d.referenz[kennzahl])}`,
						art: 'referenz' as const
					}
				]
			: []),
		...(kennzahlMedian !== null
			? [
					{
						wert: kennzahlMedian,
						text: `Median ${dezimal(kennzahlMedian, 2)} %`,
						art: 'mittel' as const
					}
				]
			: [])
	]);

	// Grenzwerte der am häufigsten gelieferten Konfiguration; weitere Versionen in der Tabelle.
	const hauptkonfiguration = $derived(
		d && d.grenzwerte.length
			? d.grenzwerte.reduce((a, b) => (b.anzahl_vorgaenge > a.anzahl_vorgaenge ? b : a))
			: null
	);

	function prozesspunkte(messgroesse: 'drehmoment' | 'winkel'): Diagrammpunkt[] {
		return (d?.punkte ?? []).map((p: Punkt) => {
			const v = p[messgroesse];
			return {
				bezeichnung: p.bezeichnung,
				wert: v?.median ?? null,
				band: v && v.p25 !== null && v.p75 !== null ? [v.p25, v.p75] : null,
				fallzahl: v?.anzahl ?? 0
			};
		});
	}

	function prozesslinien(messgroesse: 'drehmoment' | 'winkel', einheit: string): Hilfslinie[] {
		const linien: Hilfslinie[] = [];
		const k = hauptkonfiguration;
		if (k) {
			const [min, max] =
				messgroesse === 'drehmoment'
					? [k.drehmoment_min, k.drehmoment_max]
					: [k.winkel_min, k.winkel_max];
			linien.push(
				{ wert: min, text: `Min ${zahl(min, 1)} ${einheit}`, art: 'grenze' },
				{ wert: max, text: `Max ${zahl(max, 1)} ${einheit}`, art: 'grenze' }
			);
		}
		const ref =
			messgroesse === 'drehmoment' ? d?.referenz.drehmoment_median : d?.referenz.winkel_median;
		if (ref !== null && ref !== undefined) {
			linien.push({ wert: ref, text: `Ref.-Median ${zahl(ref, 1)}`, art: 'referenz' });
		}
		return linien;
	}
</script>

<Seitenkopf
	titel="Zeitliche Analyse"
	beschreibung="Wie verändern sich Kennzahlen, Drehmoment und Winkel über die Zeit – im Vergleich zu Referenz und Grenzwerten?"
/>

<Filterleiste
	dimensionen={['schraubstelle', 'prozessgruppe', 'produktvariante', 'werkstuecktraeger']}
/>

<div class="werkzeug">
	<label>
		<span>Intervall</span>
		<select bind:value={intervall}>
			<option value="woche">Kalenderwoche</option>
			<option value="tag">Produktionstag</option>
		</select>
	</label>
	<label>
		<span>Kennzahl</span>
		<select bind:value={kennzahl}>
			{#each Object.entries(kennzahlText) as [wert, text] (wert)}
				<option value={wert}>{text}</option>
			{/each}
		</select>
	</label>
</div>

<Zustand
	laedt={verlauf.laedt}
	fehler={verlauf.fehler}
	leer={!d || d.punkte.length === 0}
	erneut={verlauf.erneut}
>
	{#if d}
		<Kontextzeile kontext={d.kontext} />
		{#each d.hinweise as hinweis (hinweis)}
			<p class="hilfetext">ⓘ {hinweis}</p>
		{/each}

		<Panel titel="{kennzahlText[kennzahl]} über die Zeit">
			<Liniendiagramm
				titel="{kennzahlText[kennzahl]} je {intervall === 'woche'
					? 'Kalenderwoche'
					: 'Produktionstag'}"
				achse="{kennzahlText[kennzahl]} (%)"
				reihe={kennzahlText[kennzahl]}
				zeitraum={bereich}
				punkte={kennzahlPunkte}
				linien={kennzahlLinien}
				formatieren={(w: number) => `${dezimal(w, 2)} %`}
				abNull={kennzahl !== 'fttq'}
				schranken={kennzahl === 'fttq' ? [0, 100] : undefined}
				polsterPp={kennzahl === 'fttq' ? 5 : undefined}
			/>
		</Panel>

		{#if analysefilter.schraubstelle}
			<div class="zweispaltig">
				<Panel titel="Drehmoment {analysefilter.schraubstelle}">
					<Liniendiagramm
						titel="Liegt das Drehmoment stabil im Toleranzband?"
						achse="Drehmoment (Nm)"
						reihe="Median"
						bandName="25.–75. Perzentil"
						zeitraum={bereich}
						punkte={prozesspunkte('drehmoment')}
						linien={prozesslinien('drehmoment', 'Nm')}
						formatieren={(w: number) => dezimal(w, 1)}
					/>
				</Panel>
				<Panel titel="Winkel {analysefilter.schraubstelle}">
					<Liniendiagramm
						titel="Verschiebt sich der Drehwinkel (Drift)?"
						achse="Winkel (°)"
						reihe="Median"
						bandName="25.–75. Perzentil"
						zeitraum={bereich}
						punkte={prozesspunkte('winkel')}
						linien={prozesslinien('winkel', '°')}
						formatieren={(w: number) => dezimal(w, 1)}
					/>
				</Panel>
			</div>
			{#if d.grenzwerte.length > 1}
				<p class="hilfetext">
					ⓘ {d.grenzwerte.length} Konfigurationsversionen; eingezeichnet sind die Grenzen der häufigsten
					(#{hauptkonfiguration?.konfiguration_id}). Details unter Schraubstellen.
				</p>
			{/if}
		{:else}
			<Hinweis
				art="leer"
				titel="Drehmoment und Winkel nur je Schraubstelle"
				text="Die Stellen haben unterschiedliche Grenzwerte (6,8–205 Nm). Oben eine Schraubstelle wählen, um Median, Streuband und Grenzwerte zu sehen."
			/>
		{/if}
	{/if}
</Zustand>

<style>
	.werkzeug {
		display: flex;
		gap: var(--abstand-3);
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

	.zweispaltig {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(480px, 1fr));
		gap: var(--abstand-4);
	}
</style>
