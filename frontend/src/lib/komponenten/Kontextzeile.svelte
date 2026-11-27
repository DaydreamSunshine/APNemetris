<script lang="ts">
	import type { Schemas } from '#lib/api/client.ts';
	import { ganzzahl, zeitraum } from '#lib/format.ts';

	/** Zeigt, worüber und wogegen gerechnet wurde (Nachvollziehbarkeit jeder Zahl). */
	interface Props {
		kontext: Schemas['Analysekontext'];
		mitBasis?: boolean;
	}

	let { kontext, mitBasis = true }: Props = $props();

	const filtertext = $derived(
		Object.entries(kontext.filter)
			.map(([k, v]) => `${k}: ${v}`)
			.join(' · ')
	);
</script>

<p class="kontext hilfetext">
	<strong>Fenster:</strong>
	{ganzzahl(kontext.fallzahl)} Schraubfälle · {zeitraum(kontext.zeitraum.von, kontext.zeitraum.bis)}
	{#if filtertext}· {filtertext}{/if}
	{#if mitBasis}
		<span class="trenner">|</span>
		<strong>Vergleichsbasis:</strong>
		{kontext.basis_beschreibung} · {ganzzahl(kontext.referenz_fallzahl)} Schraubfälle
		{#if kontext.referenz_fallzahl > 0}
			· {zeitraum(kontext.referenz_zeitraum.von, kontext.referenz_zeitraum.bis)}
		{/if}
	{/if}
	<span class="trenner">|</span>
	Regelwerk {kontext.regelwerk_version}
</p>

<style>
	.kontext {
		margin: 0;
	}

	strong {
		color: var(--farbe-dunkelgrau);
		font-weight: 600;
	}

	.trenner {
		margin: 0 var(--abstand-2);
		color: var(--farbe-rahmen);
	}
</style>
