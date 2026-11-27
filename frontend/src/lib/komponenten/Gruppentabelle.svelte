<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { Schemas } from '#lib/api/client.ts';
	import { ganzzahl, prozent, prozentpunkte, zahl } from '#lib/format.ts';
	import StatusPill from '#lib/komponenten/StatusPill.svelte';
	import {
		gruppenstatusSymbol,
		gruppenstatusText,
		schweregradStufe,
		type Schweregrad
	} from '#lib/status.ts';

	type Zeile = Schemas['Gruppenzeile'];

	interface Props {
		gruppen: Zeile[];
		kennungTitel: string;
		ausgewaehlt?: string | null;
		onauswahl?: (kennung: string) => void;
		detail?: Snippet<[Zeile]>;
	}

	let { gruppen, kennungTitel, ausgewaehlt = null, onauswahl, detail }: Props = $props();

	type Spalte =
		| 'kennung'
		| 'fallzahl'
		| 'fttq'
		| 'nacharbeit'
		| 'nok'
		| 'delta'
		| 'rest'
		| 'ueberlauf'
		| 'status';
	let sortierung = $state<Spalte>('kennung');
	let absteigend = $state(false);
	let zeilenElemente = $state<Record<string, HTMLTableRowElement>>({});

	const rang: Record<Schweregrad, number> = {
		Kritisch: 4,
		Warnung: 3,
		Information: 2,
		Unbekannt: 1,
		Normal: 0
	};

	function wert(z: Zeile, s: Spalte): number | string {
		switch (s) {
			case 'kennung':
				return z.kennung;
			case 'fallzahl':
				return z.fallzahl;
			case 'fttq':
				return z.fttq.wert ?? -1;
			case 'nacharbeit':
				return z.nacharbeitsquote.wert ?? -1;
			case 'nok':
				return z.nok_rate.wert ?? -1;
			case 'delta':
				return z.nok_rate.differenz ?? -1;
			case 'rest':
				return z.vergleich_rest.z_wert ?? -99;
			case 'ueberlauf':
				return z.ueberlaufquote.wert ?? -1;
			case 'status':
				return rang[z.status];
		}
	}

	const sortiert = $derived.by(() => {
		const liste = [...gruppen];
		liste.sort((a, b) => {
			const wa = wert(a, sortierung);
			const wb = wert(b, sortierung);
			const v =
				typeof wa === 'string' && typeof wb === 'string'
					? wa.localeCompare(wb, 'de', { numeric: true })
					: Number(wa) - Number(wb);
			return absteigend ? -v : v;
		});
		return liste;
	});

	function sortieren(s: Spalte): void {
		if (sortierung === s) absteigend = !absteigend;
		else {
			sortierung = s;
			absteigend = s !== 'kennung';
		}
	}

	function ariaSort(s: Spalte): 'ascending' | 'descending' | 'none' {
		if (sortierung !== s) return 'none';
		return absteigend ? 'descending' : 'ascending';
	}

	/** Öffnet die Detailzeile und holt die Zeile an den Kopf des sichtbaren Bereichs. */
	function waehlen(z: Zeile): void {
		const warAusgewaehlt = ausgewaehlt === z.kennung;
		onauswahl?.(z.kennung);
		if (!warAusgewaehlt) {
			requestAnimationFrame(() =>
				zeilenElemente[z.kennung]?.scrollIntoView({ block: 'start', behavior: 'smooth' })
			);
		}
	}
</script>

{#snippet kopf(s: Spalte, text: string, zahlspalte = true)}
	<th class:zahl={zahlspalte} aria-sort={ariaSort(s)}>
		<button class="sortierknopf" onclick={() => sortieren(s)}>
			{text}
			<span aria-hidden="true">{sortierung === s ? (absteigend ? '▼' : '▲') : ''}</span>
		</button>
	</th>
{/snippet}

<div class="scroll">
	<table class="tabelle">
		<thead>
			<tr>
				{@render kopf('kennung', kennungTitel, false)}
				<th>Bezeichnung</th>
				{@render kopf('fallzahl', 'Fallzahl')}
				{@render kopf('fttq', 'FTTQ')}
				{@render kopf('nacharbeit', 'Nacharbeit')}
				{@render kopf('nok', 'NOK-Rate')}
				<th class="zahl">Referenz NOK</th>
				{@render kopf('delta', 'Δ zur Referenz')}
				<th class="zahl">NOK übrige</th>
				{@render kopf('rest', 'z ggü. übrigen')}
				{@render kopf('ueberlauf', 'Überlauf')}
				<th class="zahl" title="Winkelgrenze verletzt ohne NOK (A-05)">Warn. A-05</th>
				{@render kopf('status', 'Status', false)}
			</tr>
		</thead>
		<tbody>
			{#each sortiert as z (z.kennung)}
				<tr
					bind:this={zeilenElemente[z.kennung]}
					class:ausgewaehlt={ausgewaehlt === z.kennung}
					class:waehlbar={onauswahl !== undefined}
					onclick={() => waehlen(z)}
				>
					<td>
						{#if onauswahl}
							<button class="zeilenknopf" onclick={() => waehlen(z)}>
								{z.kennung}
							</button>
						{:else}
							{z.kennung}
						{/if}
					</td>
					<td class="bezeichnung" title={z.bezeichnung}>{z.bezeichnung}</td>
					<td class="zahl">{ganzzahl(z.fallzahl)}</td>
					<td class="zahl">{prozent(z.fttq.wert)}</td>
					<td class="zahl">{prozent(z.nacharbeitsquote.wert)}</td>
					<td class="zahl"><strong>{prozent(z.nok_rate.wert)}</strong></td>
					<td class="zahl">{prozent(z.nok_rate.referenzwert)}</td>
					<td class="zahl">{prozentpunkte(z.nok_rate.differenz)}</td>
					<td class="zahl">{prozent(z.vergleich_rest.rest_wert)}</td>
					<td class="zahl">{zahl(z.vergleich_rest.z_wert)}</td>
					<td class="zahl">{prozent(z.ueberlaufquote.wert)}</td>
					<td class="zahl">{ganzzahl(z.anzahl_warnungen)}</td>
					<td title={z.status_begruendung}>
						<StatusPill
							stufe={schweregradStufe[z.status]}
							symbol={gruppenstatusSymbol[z.status]}
							text={gruppenstatusText[z.status]}
						/>
					</td>
				</tr>
				{#if detail && ausgewaehlt === z.kennung}
					<tr class="detailzeile">
						<td colspan="13">{@render detail(z)}</td>
					</tr>
				{/if}
			{/each}
		</tbody>
	</table>
</div>
<p class="hilfetext fuss">
	Status = auffälligster Vergleich (gegen Vergleichsbasis bzw. gegen die übrigen Gruppen),
	Begründung per Tooltip. Kleine Fallzahlen → unsicher.
</p>

<style>
	.scroll {
		overflow: auto;
		max-height: 72vh;
	}

	.bezeichnung {
		max-width: 260px;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.sortierknopf,
	.zeilenknopf {
		padding: 0;
		border: none;
		background: none;
		color: inherit;
		font: inherit;
		cursor: pointer;
	}

	.zeilenknopf {
		font-weight: 600;
		text-decoration: underline;
		text-decoration-color: var(--farbe-rahmen);
	}

	tr.waehlbar {
		cursor: pointer;
	}

	tr.ausgewaehlt td {
		background: var(--farbe-flaeche-sekundaer);
		box-shadow: inset 0 -1px 0 var(--farbe-akzent);
	}

	tr.ausgewaehlt td:first-child {
		box-shadow: inset 3px 0 0 var(--farbe-akzent);
	}

	tr.ausgewaehlt .zeilenknopf {
		text-decoration-color: var(--farbe-akzent);
		text-decoration-thickness: 2px;
	}

	tr.detailzeile td {
		padding: var(--abstand-3) var(--abstand-4);
		background: var(--farbe-flaeche-sekundaer);
	}

	.fuss {
		margin-top: var(--abstand-2);
	}
</style>
