<script lang="ts">
	import Gruppenseite from '#lib/komponenten/Gruppenseite.svelte';
</script>

<Gruppenseite
	titel="Werkstückträger"
	beschreibung="Häufen sich NOK auf bestimmten Werkstückträgern?"
	pfad="/api/werkstuecktraeger"
	dimension="werkstuecktraeger"
	kennungTitel="Werkstückträger"
	filterDimensionen={['schraubstelle', 'prozessgruppe', 'produktvariante']}
/>
