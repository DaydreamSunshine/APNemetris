<script lang="ts">
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, type Schemas } from '#lib/api/client.ts';
	import { filterQuery } from '#lib/filter.svelte.ts';
	import { ganzzahl, zahl } from '#lib/format.ts';
	import Filterleiste from '#lib/komponenten/Filterleiste.svelte';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Kontextzeile from '#lib/komponenten/Kontextzeile.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';

	const abfrage = new Abfrage<Schemas['KorrelationenAntwort']>();

	$effect(() => {
		const query = filterQuery(true);
		void abfrage.laden(() => apiGet('/api/korrelationen', { query }));
	});

	function zelle(wert: string | number | null): string {
		if (wert === null) return '–';
		if (typeof wert === 'string') return wert;
		return Number.isInteger(wert) ? ganzzahl(wert) : zahl(wert, 3);
	}
</script>

<Seitenkopf
	titel="Korrelationen"
	beschreibung="Welche Zusammenhänge zeigt der feste Katalog K1–K6? Keine freie Suche, keine Ursachenaussage."
/>

<Filterleiste
	dimensionen={['schraubstelle', 'prozessgruppe', 'produktvariante', 'werkstuecktraeger']}
	mitBasis={false}
/>

<Zustand
	laedt={abfrage.laedt}
	fehler={abfrage.fehler}
	leer={!abfrage.daten || abfrage.daten.kontext.fallzahl === 0}
	erneut={abfrage.erneut}
>
	{#if abfrage.daten}
		<Kontextzeile kontext={abfrage.daten.kontext} mitBasis={false} />
		<Hinweis art="leer" titel={abfrage.daten.hinweis_kausalitaet} />
		{#each abfrage.daten.korrelationen as k (k.katalog_id)}
			<Panel titel="{k.katalog_id} · {k.titel}">
				<div class="kopf">
					<div>
						<p>{k.aussage}</p>
						<p class="hilfetext">Verfahren: {k.verfahren} · Guardrail: {k.guardrail}</p>
					</div>
					<dl class="werte">
						<div>
							<dt>{k.koeffizient_art}</dt>
							<dd>{zahl(k.koeffizient, 3)}</dd>
						</div>
						{#if k.pruefgroesse !== null}
							<div>
								<dt>Prüfgröße{k.freiheitsgrade !== null ? ` (df ${k.freiheitsgrade})` : ''}</dt>
								<dd>{zahl(k.pruefgroesse, 2)}</dd>
							</div>
						{/if}
						{#if k.p_wert !== null}
							<div>
								<dt>p-Wert</dt>
								<dd>{k.p_wert < 0.0001 ? '< 0,0001' : zahl(k.p_wert, 4)}</dd>
							</div>
						{/if}
						<div>
							<dt>Fallzahl</dt>
							<dd>{ganzzahl(k.fallzahl)}</dd>
						</div>
					</dl>
				</div>
				{#if k.tabelle && k.tabelle.zeilen.length}
					<div class="scroll">
						<table class="tabelle">
							<thead>
								<tr>
									{#each k.tabelle.spalten as s, i (s)}
										<th class:zahl={i > 0}>{s}</th>
									{/each}
								</tr>
							</thead>
							<tbody>
								{#each k.tabelle.zeilen as zeile, z (z)}
									<tr>
										{#each zeile as w, i (i)}
											<td class:zahl={i > 0 && typeof w !== 'string'}>{zelle(w)}</td>
										{/each}
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
				<ul class="hinweise hilfetext">
					{#each k.hinweise as h (h)}
						<li>{h}</li>
					{/each}
				</ul>
			</Panel>
		{/each}
	{/if}
</Zustand>

<style>
	.kopf {
		display: flex;
		justify-content: space-between;
		gap: var(--abstand-6);
		margin-bottom: var(--abstand-3);
	}

	.kopf > div {
		display: grid;
		gap: var(--abstand-1);
	}

	.werte {
		display: flex;
		gap: var(--abstand-5);
		margin: 0;
	}

	.werte dt {
		max-width: 180px;
		color: var(--farbe-dunkelgrau);
		font: var(--text-hilfe);
	}

	.werte dd {
		margin: 0;
		font: 700 18px/1.3 var(--schrift);
		font-variant-numeric: tabular-nums;
	}

	.scroll {
		overflow-x: auto;
	}

	.hinweise {
		margin: var(--abstand-3) 0 0;
		padding-left: var(--abstand-5);
	}
</style>
