<script lang="ts" module>
	import type { Statusstufe } from '#lib/status.ts';

	const standardtexte: Record<Statusstufe, string> = {
		normal: 'Normal',
		information: 'Info',
		warnung: 'Warnung',
		kritisch: 'Kritisch',
		unbekannt: 'Unbekannt'
	};

	// Status nie allein über Farbe: jede Stufe hat zusätzlich Symbol und Text.
	const symbole: Record<Statusstufe, string> = {
		normal: '✓',
		information: 'i',
		warnung: '!',
		kritisch: '✕',
		unbekannt: '?'
	};
</script>

<script lang="ts">
	interface Props {
		stufe: Statusstufe;
		text?: string;
		/** Überschreibt das Standard-Symbol (immer genau ein Zeichen). */
		symbol?: string;
	}

	let { stufe, text, symbol }: Props = $props();
</script>

<span class="pille {stufe}">
	<span class="symbol" aria-hidden="true">{symbol ?? symbole[stufe]}</span>
	{text ?? standardtexte[stufe]}
</span>

<style>
	.pille {
		display: inline-flex;
		align-items: center;
		gap: var(--abstand-1);
		height: 24px;
		padding: 0 var(--abstand-3) 0 var(--abstand-2);
		border-radius: var(--radius-pille);
		font: 600 13px/1 var(--schrift);
		white-space: nowrap;
	}

	.symbol {
		display: inline-block;
		width: 12px;
		text-align: center;
		font-weight: 700;
	}

	.normal {
		background: var(--status-normal);
		color: var(--farbe-dunkel);
	}

	.information {
		background: var(--status-information);
		color: #ffffff;
	}

	.warnung {
		background: var(--status-warnung);
		color: var(--farbe-dunkel);
	}

	.kritisch {
		background: var(--status-kritisch);
		color: #ffffff;
	}

	.unbekannt {
		background: var(--farbe-rahmen);
		color: var(--farbe-dunkel);
	}
</style>
