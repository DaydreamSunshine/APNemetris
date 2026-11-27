<script lang="ts">
	import { onMount } from 'svelte';
	import { Abfrage } from '#lib/abfrage.svelte.ts';
	import { apiGet, type Schemas } from '#lib/api/client.ts';
	import { dezimal } from '#lib/format.ts';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import Zustand from '#lib/komponenten/Zustand.svelte';
	import { bewertungStufe, bewertungText } from '#lib/status.ts';

	const abfrage = new Abfrage<Schemas['RegelwerkAntwort']>();
	onMount(() => void abfrage.laden(() => apiGet('/api/regelwerk')));
</script>

<Seitenkopf
	titel="Regelwerk"
	beschreibung="Nach welcher Methodik bewertet das Backend? Deterministisch, versioniert, ohne gelernte Modelle."
/>

<Zustand
	laedt={abfrage.laedt}
	fehler={abfrage.fehler}
	leer={!abfrage.daten}
	erneut={abfrage.erneut}
>
	{#if abfrage.daten}
		{@const r = abfrage.daten}
		<Panel titel="Version {r.version}" hervorgehoben>
			<p>{r.grundsatz}</p>
		</Panel>

		<Panel titel="Kennzahlen und Vergleichsbasen">
			<table class="tabelle">
				<tbody>
					{#each r.kennzahlen as k (k.kennzahl)}
						<tr><th>{k.bezeichnung}</th><td>{k.definition}</td></tr>
					{/each}
					{#each r.basen as b (b.basis)}
						<tr><th>Basis „{b.basis}“</th><td>{b.beschreibung}</td></tr>
					{/each}
				</tbody>
			</table>
		</Panel>

		<Panel titel="Klassifikation je Erstversuch (Prüfreihenfolge)">
			<table class="tabelle">
				<thead>
					<tr><th>Fehlercode</th><th>Klasse</th><th>Bewertung</th><th>Regel</th></tr>
				</thead>
				<tbody>
					{#each r.klassen as k (k.klasse)}
						<tr>
							<td class="mono">{k.modus}</td>
							<td>{k.bezeichnung} <span class="hilfetext mono">{k.klasse}</span></td>
							<td>
								<StatusPill stufe={bewertungStufe[k.bewertung]} text={bewertungText[k.bewertung]} />
							</td>
							<td class="umbruch">{k.regel}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</Panel>

		<Panel titel="Auffälligkeits-Regelkatalog">
			<table class="tabelle">
				<thead>
					<tr><th>ID</th><th>Regel</th><th>Eingaben</th><th>Verfahren</th><th>Schweregrad</th></tr>
				</thead>
				<tbody>
					{#each r.regeln as regel (regel.id)}
						<tr>
							<td class="mono">{regel.id}</td>
							<td class="umbruch">
								<strong>{regel.titel}</strong><br /><span class="hilfetext">{regel.typ}</span>
							</td>
							<td class="umbruch">{regel.eingaben}</td>
							<td class="umbruch">{regel.verfahren}</td>
							<td class="umbruch">{regel.schweregrad}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</Panel>

		<Panel titel="Korrelationskatalog">
			<table class="tabelle">
				<thead><tr><th>ID</th><th>Zusammenhang</th><th>Verfahren</th><th>Guardrail</th></tr></thead>
				<tbody>
					{#each r.korrelationen as k (k.id)}
						<tr>
							<td class="mono">{k.id}</td>
							<td class="umbruch">{k.titel}</td>
							<td class="umbruch">{k.verfahren}</td>
							<td class="umbruch">{k.guardrail}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</Panel>

		<Panel titel="Parameter">
			<table class="tabelle">
				<thead><tr><th>Name</th><th class="zahl">Wert</th><th>Bedeutung</th></tr></thead>
				<tbody>
					{#each r.parameter as p (p.name)}
						<tr>
							<td class="mono">{p.name}</td>
							<td class="zahl">
								{Number.isInteger(p.wert) ? p.wert : dezimal(p.wert, p.wert < 0.01 ? 3 : 2)}
							</td>
							<td class="umbruch">{p.beschreibung}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</Panel>
	{/if}
</Zustand>

<style>
	.umbruch {
		white-space: normal;
	}

	th {
		vertical-align: top;
	}
</style>
