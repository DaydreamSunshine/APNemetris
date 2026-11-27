<script lang="ts" module>
	export interface Diagrammpunkt {
		bezeichnung: string;
		wert: number | null;
		/** Streuband, z. B. 25.–75. Perzentil. */
		band?: [number, number] | null;
		fallzahl: number;
	}

	export interface Hilfslinie {
		wert: number;
		text: string;
		art: 'referenz' | 'grenze' | 'mittel';
	}
</script>

<script lang="ts">
	import { ganzzahl } from '#lib/format.ts';

	interface Props {
		titel: string;
		/** Achsenbeschriftung inkl. Einheit, z. B. "NOK-Rate (%)". */
		achse: string;
		reihe: string;
		bandName?: string;
		zeitraum: string;
		punkte: Diagrammpunkt[];
		linien?: Hilfslinie[];
		formatieren: (wert: number) => string;
		/** Achse bei 0 beginnen (für Anteile). */
		abNull?: boolean;
		/** Achsenpolster in absoluten Einheiten (z. B. Prozentpunkten). */
		polsterPp?: number;
		/** Achsenbereich auf dieses Intervall begrenzen, z. B. [0, 100]. */
		schranken?: [number, number];
	}

	let {
		titel,
		achse,
		reihe,
		bandName,
		zeitraum,
		punkte,
		linien = [],
		formatieren,
		abNull = false,
		polsterPp,
		schranken
	}: Props = $props();

	const hoehe = 260;
	const rand = { oben: 12, rechts: 150, unten: 44, links: 84 };
	let breite = $state(720);
	let aktiv = $state<number | null>(null);
	let tabelle = $state(false);

	const innenBreite = $derived(Math.max(120, breite - rand.links - rand.rechts));
	const innenHoehe = hoehe - rand.oben - rand.unten;

	const bereich = $derived.by(() => {
		const werte: number[] = [];
		for (const p of punkte) {
			if (p.wert !== null) werte.push(p.wert);
			if (p.band) werte.push(p.band[0], p.band[1]);
		}
		for (const l of linien) werte.push(l.wert);
		if (werte.length === 0) return { min: 0, max: 1 };
		let min = Math.min(...werte);
		let max = Math.max(...werte);
		if (abNull) min = 0;
		if (max === min) max = min + (min === 0 ? 1 : Math.abs(min) * 0.1);
		const polster = polsterPp ?? (max - min) * 0.08;
		let unten = abNull ? 0 : min - polster;
		let oben = max + polster;
		if (schranken) {
			unten = Math.max(schranken[0], unten);
			oben = Math.min(schranken[1], oben);
		}
		return { min: unten, max: oben };
	});

	function schritt(spanne: number): number {
		const roh = spanne / 5;
		const basis = 10 ** Math.floor(Math.log10(roh));
		const faktor = roh / basis;
		return (faktor >= 5 ? 10 : faktor >= 2 ? 5 : faktor >= 1 ? 2 : 1) * basis;
	}

	const ticks = $derived.by(() => {
		const s = schritt(bereich.max - bereich.min);
		const liste: number[] = [];
		for (let t = Math.ceil(bereich.min / s) * s; t <= bereich.max + 1e-12; t += s) {
			liste.push(Number(t.toPrecision(12)));
		}
		return liste;
	});

	function x(i: number): number {
		if (punkte.length <= 1) return rand.links + innenBreite / 2;
		return rand.links + (i / (punkte.length - 1)) * innenBreite;
	}

	function y(wert: number): number {
		return rand.oben + (1 - (wert - bereich.min) / (bereich.max - bereich.min)) * innenHoehe;
	}

	const pfad = $derived.by(() => {
		let d = '';
		let offen = false;
		punkte.forEach((p, i) => {
			if (p.wert === null) {
				offen = false;
				return;
			}
			d += `${offen ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.wert).toFixed(1)}`;
			offen = true;
		});
		return d;
	});

	const bandPfad = $derived.by(() => {
		const mitBand = punkte.map((p, i) => ({ p, i })).filter((e) => e.p.band);
		if (mitBand.length < 2) return '';
		const oben = mitBand.map(({ p, i }) => `${x(i).toFixed(1)},${y(p.band![1]).toFixed(1)}`);
		const unten = mitBand
			.slice()
			.reverse()
			.map(({ p, i }) => `${x(i).toFixed(1)},${y(p.band![0]).toFixed(1)}`);
		return `M${oben.join('L')}L${unten.join('L')}Z`;
	});

	const beschriftungsabstand = $derived(Math.max(1, Math.ceil(punkte.length / 10)));

	// Beschriftungen der Hilfslinien so verschieben, dass sie sich nicht überlappen.
	const linienPositionen = $derived.by(() => {
		const positionen = linien.map((l) => ({ l, y: y(l.wert) })).sort((a, b) => a.y - b.y);
		const mindestabstand = 14;
		for (let i = 1; i < positionen.length; i++) {
			if (positionen[i].y - positionen[i - 1].y < mindestabstand) {
				positionen[i].y = positionen[i - 1].y + mindestabstand;
			}
		}
		return positionen;
	});

	function zeigerBewegen(ereignis: PointerEvent): void {
		const svg = ereignis.currentTarget as SVGRectElement;
		const r = svg.getBoundingClientRect();
		const px = ereignis.clientX - r.left;
		if (punkte.length === 0) return;
		const anteil = punkte.length === 1 ? 0 : px / r.width;
		aktiv = Math.min(punkte.length - 1, Math.max(0, Math.round(anteil * (punkte.length - 1))));
	}

	function taste(ereignis: KeyboardEvent): void {
		if (punkte.length === 0) return;
		if (ereignis.key === 'ArrowRight') aktiv = Math.min(punkte.length - 1, (aktiv ?? -1) + 1);
		else if (ereignis.key === 'ArrowLeft') aktiv = Math.max(0, (aktiv ?? punkte.length) - 1);
		else if (ereignis.key === 'Escape') aktiv = null;
		else return;
		ereignis.preventDefault();
	}

	const tooltipLinks = $derived(aktiv === null ? 0 : Math.min(x(aktiv) + 12, breite - 200));
	const gesamtFallzahl = $derived(punkte.reduce((s, p) => s + p.fallzahl, 0));
</script>

<figure class="diagramm">
	<figcaption>
		<div>
			<h4>{titel}</h4>
			<p class="hilfetext">{zeitraum} · {ganzzahl(gesamtFallzahl)} Schraubfälle</p>
		</div>
		<button class="knopf klein" onclick={() => (tabelle = !tabelle)} aria-pressed={tabelle}>
			{tabelle ? 'Diagramm anzeigen' : 'Tabelle anzeigen'}
		</button>
	</figcaption>

	<ul class="legende" aria-label="Legende">
		<li><span class="schluessel reihe"></span>{reihe}</li>
		{#if bandName && bandPfad}
			<li><span class="schluessel band"></span>{bandName}</li>
		{/if}
		{#if linien.some((l) => l.art === 'referenz')}
			<li><span class="schluessel referenz"></span>Referenz</li>
		{/if}
		{#if linien.some((l) => l.art === 'grenze')}
			<li><span class="schluessel grenze"></span>Technische Grenzwerte</li>
		{/if}
		{#if linien.some((l) => l.art === 'mittel')}
			<li><span class="schluessel mittel"></span>Median</li>
		{/if}
	</ul>

	{#if tabelle}
		<table class="tabelle">
			<thead>
				<tr>
					<th>Zeitfenster</th>
					<th class="zahl">{reihe}</th>
					{#if bandName}<th class="zahl">{bandName}</th>{/if}
					<th class="zahl">Fallzahl</th>
				</tr>
			</thead>
			<tbody>
				{#each punkte as p (p.bezeichnung)}
					<tr>
						<td>{p.bezeichnung}</td>
						<td class="zahl">{p.wert === null ? '–' : formatieren(p.wert)}</td>
						{#if bandName}
							<td class="zahl">
								{p.band ? `${formatieren(p.band[0])} – ${formatieren(p.band[1])}` : '–'}
							</td>
						{/if}
						<td class="zahl">{ganzzahl(p.fallzahl)}</td>
					</tr>
				{/each}
			</tbody>
		</table>
	{:else}
		<div class="flaeche" bind:clientWidth={breite}>
			<svg width={breite} height={hoehe} role="img" aria-label="{titel}, {zeitraum}">
				<!-- Raster und y-Achse -->
				{#each ticks as t (t)}
					<line class="raster" x1={rand.links} x2={rand.links + innenBreite} y1={y(t)} y2={y(t)} />
					<text class="achsentext" x={rand.links - 8} y={y(t)} text-anchor="end" dy="0.32em">
						{formatieren(t)}
					</text>
				{/each}
				<text
					class="achsentitel"
					transform="translate(12 {rand.oben + innenHoehe / 2}) rotate(-90)"
					text-anchor="middle"
				>
					{achse}
				</text>

				<!-- x-Achse -->
				<line
					class="achse"
					x1={rand.links}
					x2={rand.links + innenBreite}
					y1={rand.oben + innenHoehe}
					y2={rand.oben + innenHoehe}
				/>
				{#each punkte as p, i (p.bezeichnung)}
					{#if i % beschriftungsabstand === 0}
						<text class="achsentext" x={x(i)} y={rand.oben + innenHoehe + 18} text-anchor="middle">
							{p.bezeichnung}
						</text>
					{/if}
				{/each}
				<text
					class="achsentitel"
					x={rand.links + innenBreite / 2}
					y={hoehe - 4}
					text-anchor="middle"
				>
					Zeitfenster
				</text>

				{#if bandPfad}
					<path class="band" d={bandPfad} />
				{/if}

				{#each linien as l (l.text + l.wert)}
					<line
						class={l.art}
						x1={rand.links}
						x2={rand.links + innenBreite}
						y1={y(l.wert)}
						y2={y(l.wert)}
					/>
				{/each}
				{#each linienPositionen as p (p.l.text + p.l.wert)}
					<text class="linientext" x={rand.links + innenBreite + 6} y={p.y} dy="0.32em">
						{p.l.text}
					</text>
				{/each}

				<path class="reihe" d={pfad} />
				{#each punkte as p, i (p.bezeichnung)}
					{#if p.wert !== null}
						<circle class="marke" class:aktiv={aktiv === i} cx={x(i)} cy={y(p.wert)} r="4" />
					{/if}
				{/each}

				{#if aktiv !== null}
					<line
						class="fadenkreuz"
						x1={x(aktiv)}
						x2={x(aktiv)}
						y1={rand.oben}
						y2={rand.oben + innenHoehe}
					/>
				{/if}

				<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
				<rect
					class="treffer"
					x={rand.links - 8}
					y={rand.oben}
					width={innenBreite + 16}
					height={innenHoehe}
					tabindex="0"
					role="presentation"
					onpointermove={zeigerBewegen}
					onpointerleave={() => (aktiv = null)}
					onkeydown={taste}
					onblur={() => (aktiv = null)}
				/>
			</svg>

			{#if aktiv !== null && punkte[aktiv]}
				{@const p = punkte[aktiv]}
				<div class="tooltip" style:left="{tooltipLinks}px" role="status">
					<div class="tooltip-titel">{p.bezeichnung}</div>
					<div class="tooltip-zeile">
						<span class="schluessel reihe"></span>
						<strong>{p.wert === null ? '–' : formatieren(p.wert)}</strong>
						<span>{reihe}</span>
					</div>
					{#if p.band && bandName}
						<div class="tooltip-zeile">
							<span class="schluessel band"></span>
							<strong>{formatieren(p.band[0])} – {formatieren(p.band[1])}</strong>
							<span>{bandName}</span>
						</div>
					{/if}
					{#each linien.filter((l) => l.art === 'referenz') as l (l.text)}
						<div class="tooltip-zeile">
							<span class="schluessel referenz"></span>
							<strong>{formatieren(l.wert)}</strong>
							<span>Referenz</span>
						</div>
					{/each}
					<div class="tooltip-zeile hilfetext">n = {ganzzahl(p.fallzahl)} Schraubfälle</div>
				</div>
			{/if}
		</div>
	{/if}
</figure>

<style>
	.diagramm {
		--reihe: #257de0;
		display: grid;
		gap: var(--abstand-2);
		margin: 0;
	}

	figcaption {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: var(--abstand-3);
	}

	h4 {
		margin: 0;
		font: 600 15px/1.3 var(--schrift);
	}

	.knopf.klein {
		height: 28px;
		font-size: 13px;
	}

	.legende {
		display: flex;
		flex-wrap: wrap;
		gap: var(--abstand-4);
		margin: 0;
		padding: 0;
		list-style: none;
		font: var(--text-hilfe);
		color: var(--farbe-dunkelgrau);
	}

	.legende li,
	.tooltip-zeile {
		display: flex;
		align-items: center;
		gap: var(--abstand-2);
	}

	.schluessel {
		display: inline-block;
		width: 16px;
		height: 0;
		border-top: 2px solid var(--reihe);
	}

	.schluessel.band {
		height: 8px;
		border: none;
		background: color-mix(in srgb, var(--reihe) 18%, transparent);
	}

	.schluessel.referenz {
		border-top: 2px dashed var(--farbe-mittelgrau);
	}

	.schluessel.grenze {
		border-top: 2px dotted var(--farbe-dunkel);
	}

	.schluessel.mittel {
		border-top: 2px dashed var(--farbe-akzent);
	}

	.flaeche {
		position: relative;
		width: 100%;
	}

	svg {
		display: block;
		overflow: visible;
	}

	.raster {
		stroke: var(--farbe-rahmen);
		stroke-width: 1;
		opacity: 0.6;
	}

	.achse {
		stroke: var(--farbe-mittelgrau);
		stroke-width: 1;
	}

	.achsentext,
	.linientext {
		fill: var(--farbe-dunkelgrau);
		font: 400 12px var(--schrift);
		font-variant-numeric: tabular-nums;
	}

	.achsentitel {
		fill: var(--farbe-dunkelgrau);
		font: 600 12px var(--schrift);
	}

	.band {
		fill: color-mix(in srgb, var(--reihe) 18%, transparent);
	}

	.reihe {
		fill: none;
		stroke: var(--reihe);
		stroke-width: 2;
		stroke-linejoin: round;
		stroke-linecap: round;
	}

	.marke {
		fill: var(--reihe);
		stroke: var(--farbe-flaeche);
		stroke-width: 2;
	}

	.marke.aktiv {
		r: 5;
	}

	.referenz {
		stroke: var(--farbe-mittelgrau);
		stroke-width: 1.5;
		stroke-dasharray: 6 4;
	}

	.grenze {
		stroke: var(--farbe-dunkel);
		stroke-width: 1.5;
		stroke-dasharray: 2 3;
	}

	.mittel {
		stroke: var(--farbe-akzent);
		stroke-width: 1.5;
		stroke-dasharray: 6 4;
	}

	.fadenkreuz {
		stroke: var(--farbe-dunkelgrau);
		stroke-width: 1;
	}

	.treffer {
		fill: transparent;
		cursor: crosshair;
		outline: none;
	}

	.treffer:focus-visible {
		stroke: var(--status-information);
		stroke-width: 2;
	}

	.tooltip {
		position: absolute;
		top: 8px;
		display: grid;
		gap: var(--abstand-1);
		min-width: 180px;
		padding: var(--abstand-2) var(--abstand-3);
		border: 1px solid var(--farbe-rahmen);
		border-radius: var(--radius-panel);
		background: var(--farbe-flaeche);
		box-shadow: 0 2px 8px rgb(33 40 46 / 12%);
		font: var(--text-tabelle);
		font-variant-numeric: tabular-nums;
		pointer-events: none;
	}

	.tooltip-titel {
		font-weight: 600;
	}
</style>
