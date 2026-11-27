<script lang="ts">
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, type Schemas } from '#lib/api/client.ts';
	import { filterQuery } from '#lib/filter.svelte.ts';
	import {
		dezimal,
		ganzzahl,
		prozent,
		prozentpunkte,
		wertMitEinheit,
		zahl,
		zeitpunkt,
		zeitraum
	} from '#lib/format.ts';
	import Filterleiste from '#lib/komponenten/Filterleiste.svelte';
	import Kennzahl from '#lib/komponenten/Kennzahl.svelte';
	import Kontextzeile from '#lib/komponenten/Kontextzeile.svelte';
	import Liniendiagramm from '#lib/komponenten/Liniendiagramm.svelte';
	import Modustabelle from '#lib/komponenten/Modustabelle.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';
	import { schweregradStufe, type Statusstufe } from '#lib/status.ts';

	const kennzahlen = new Abfrage<Schemas['KennzahlenAntwort']>();
	const verlauf = new Abfrage<Schemas['VerlaufAntwort']>();
	const alarme = new Abfrage<Schemas['AlarmLesen'][]>();

	$effect(() => {
		const query = filterQuery();
		void kennzahlen.laden(() => apiGet('/api/kennzahlen', { query }));
		void verlauf.laden(() => apiGet('/api/verlauf', { query: { ...query, intervall: 'woche' } }));
	});

	onMount(() => {
		void alarme.laden(() => apiGet('/api/alarme', { query: { status: 'offen' } }));
	});

	const gleicheBasis = $derived(
		kennzahlen.daten
			? kennzahlen.daten.kontext.basis === 'gesamt' &&
					Object.keys(kennzahlen.daten.kontext.filter).every(
						(k) => !['batch', 'von', 'bis'].includes(k)
					)
			: true
	);

	function status(k: Schemas['Anteilskennzahl']): { stufe: Statusstufe; text: string } | undefined {
		if (gleicheBasis) return undefined;
		if (!k.belastbar) return { stufe: 'unbekannt', text: 'n zu klein' };
		const texte = {
			Normal: 'unauffällig',
			Information: 'besser',
			Warnung: 'Warnung',
			Kritisch: 'Kritisch',
			Unbekannt: 'Unbekannt'
		} as const;
		return { stufe: schweregradStufe[k.schweregrad], text: texte[k.schweregrad] };
	}

	const nokPunkte = $derived(
		(verlauf.daten?.punkte ?? []).map((p) => ({
			bezeichnung: p.bezeichnung,
			wert: p.nok_rate === null ? null : p.nok_rate * 100,
			fallzahl: p.fallzahl
		}))
	);
</script>

<Seitenkopf
	titel="Qualitätsübersicht"
	beschreibung="Wie entwickeln sich FTTQ, Nacharbeitsquote und NOK-Rate – und gegenüber welcher Referenz?"
/>

<Filterleiste
	dimensionen={['schraubstelle', 'prozessgruppe', 'produktvariante', 'werkstuecktraeger']}
/>

<Zustand
	laedt={kennzahlen.laedt}
	fehler={kennzahlen.fehler}
	leer={!kennzahlen.daten || kennzahlen.daten.kontext.fallzahl === 0}
	leerText="Noch keine Daten übernommen oder Filter zu eng. Daten über „Datenstand“ importieren."
	erneut={kennzahlen.erneut}
>
	{#if kennzahlen.daten}
		{@const d = kennzahlen.daten}
		<Kontextzeile kontext={d.kontext} />
		<div class="kacheln">
			{#each d.kennzahlen as k (k.kennzahl)}
				<Kennzahl
					bezeichnung={k.bezeichnung}
					wert={k.wert === null ? '–' : dezimal(k.wert * 100)}
					einheit="%"
					zeitraum={zeitraum(k.zeitraum.von, k.zeitraum.bis)}
					fallzahl="{ganzzahl(k.zaehler)} von {ganzzahl(k.fallzahl)} Schraubfällen"
					referenz="Referenz: {prozent(k.referenzwert)} · Δ {prozentpunkte(k.differenz)} · z {zahl(
						k.z_wert
					)}"
					status={status(k)}
				/>
			{/each}
			<Kennzahl
				bezeichnung="Endergebnis NOK"
				wert={ganzzahl(d.endergebnis_nok)}
				zeitraum={zeitraum(d.kontext.zeitraum.von, d.kontext.zeitraum.bis)}
				fallzahl="{ganzzahl(d.kontext.fallzahl)} Schraubfälle"
				referenz="Status 00 mit SPS N (Nacharbeit erfolglos)"
			/>
		</div>
		{#each d.hinweise as hinweis (hinweis)}
			<p class="hilfetext">ⓘ {hinweis}</p>
		{/each}
	{/if}
</Zustand>

<div class="zweispaltig">
	<Panel titel="NOK-Rate je Kalenderwoche">
		<Zustand
			laedt={verlauf.laedt}
			fehler={verlauf.fehler}
			leer={!verlauf.daten || verlauf.daten.punkte.length === 0}
			erneut={verlauf.erneut}
		>
			{#if verlauf.daten}
				<Liniendiagramm
					titel="Entwickelt sich die NOK-Rate über die Zeit?"
					achse="NOK-Rate (%)"
					reihe="NOK-Rate je Woche"
					zeitraum={zeitraum(
						verlauf.daten.kontext.zeitraum.von,
						verlauf.daten.kontext.zeitraum.bis
					)}
					punkte={nokPunkte}
					linien={verlauf.daten.referenz.nok_rate === null
						? []
						: [
								{
									wert: verlauf.daten.referenz.nok_rate * 100,
									text: `Referenz ${prozent(verlauf.daten.referenz.nok_rate)}`,
									art: 'referenz'
								}
							]}
					formatieren={(w: number) => `${dezimal(w, 2)} %`}
					abNull
				/>
			{/if}
		</Zustand>
	</Panel>

	<Panel titel="Offene Alarme">
		{#snippet aktionen()}
			<a class="knopf" href={resolve('/alarme')}>Alle Alarme</a>
		{/snippet}
		<Zustand
			laedt={alarme.laedt}
			fehler={alarme.fehler}
			leer={!alarme.daten || alarme.daten.length === 0}
			leerTitel="Keine offenen Alarme"
			leerText="Alarme entstehen beim Import neuer Datenwellen."
			erneut={alarme.erneut}
		>
			<ul class="alarmliste">
				{#each (alarme.daten ?? []).slice(0, 6) as a (a.id)}
					<li>
						<StatusPill stufe={schweregradStufe[a.schweregrad]} text={a.schweregrad} />
						<a href={resolve('/alarme/[id]', { id: String(a.id) })}>{a.titel}</a>
						<span class="hilfetext">
							{wertMitEinheit(a.aktueller_wert, a.einheit)} · Ref. {wertMitEinheit(
								a.referenzwert,
								a.einheit
							)} · n = {ganzzahl(a.fallzahl)} · {a.fenster} · erkannt {zeitpunkt(a.erkannt_am)}
						</span>
					</li>
				{/each}
			</ul>
		</Zustand>
	</Panel>
</div>

<Panel titel="Fehlermodi (gut/schlecht je Verschraubung)">
	<Zustand
		laedt={kennzahlen.laedt}
		fehler={kennzahlen.fehler}
		leer={!kennzahlen.daten || kennzahlen.daten.kontext.fallzahl === 0}
		erneut={kennzahlen.erneut}
	>
		{#if kennzahlen.daten}
			<Modustabelle modi={kennzahlen.daten.modi} />
		{/if}
	</Zustand>
</Panel>

<style>
	.kacheln {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
		gap: var(--abstand-3);
		margin-top: var(--abstand-3);
	}

	.zweispaltig {
		display: grid;
		grid-template-columns: minmax(0, 3fr) minmax(320px, 2fr);
		gap: var(--abstand-4);
	}

	.alarmliste {
		display: grid;
		gap: var(--abstand-3);
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.alarmliste li {
		display: grid;
		grid-template-columns: auto 1fr;
		gap: var(--abstand-1) var(--abstand-2);
		align-items: center;
	}

	.alarmliste .hilfetext {
		grid-column: 2;
	}

	@media (max-width: 1100px) {
		.zweispaltig {
			grid-template-columns: 1fr;
		}
	}
</style>
