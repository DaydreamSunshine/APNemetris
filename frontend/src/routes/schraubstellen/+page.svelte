<script lang="ts">
	import Gruppenseite from '#lib/komponenten/Gruppenseite.svelte';
</script>

<Gruppenseite
	titel="Schraubstellenvergleich"
	beschreibung="Welche Schraubstellen weichen von der Referenz oder von den übrigen Stellen ab?"
	pfad="/api/schraubstellen"
	dimension="schraubstelle"
	kennungTitel="Schraubstelle"
	filterDimensionen={['prozessgruppe', 'produktvariante', 'werkstuecktraeger']}
/>
