<script lang="ts">
	import type { Snippet } from 'svelte';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';

	/** Einheitliche Lade-, Fehler- und Leerdarstellung um einen Inhalt. */
	interface Props {
		laedt: boolean;
		fehler: string | null;
		leer: boolean;
		ladeTitel?: string;
		leerTitel?: string;
		leerText?: string;
		erneut?: () => void;
		children: Snippet;
	}

	let {
		laedt,
		fehler,
		leer,
		ladeTitel = 'Daten werden geladen',
		leerTitel = 'Für den gewählten Kontext liegen keine Daten vor',
		leerText = 'Filter anpassen oder zurücksetzen.',
		erneut,
		children
	}: Props = $props();
</script>

{#if fehler}
	<Hinweis art="fehler" titel={fehler} text="Prüfe, ob das Backend läuft, und versuche es erneut.">
		{#if erneut}
			<button class="knopf" onclick={erneut}>Erneut versuchen</button>
		{/if}
	</Hinweis>
{:else if laedt && leer}
	<Hinweis art="laden" titel={ladeTitel} />
{:else if leer}
	<Hinweis art="leer" titel={leerTitel} text={leerText} />
{:else}
	<div class:aktualisiert={laedt} aria-busy={laedt}>
		{@render children()}
	</div>
{/if}

<style>
	.aktualisiert {
		opacity: 0.6;
		transition: opacity 0.2s;
	}
</style>
