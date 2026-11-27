<script lang="ts">
	import Gruppenseite from '#lib/komponenten/Gruppenseite.svelte';
</script>

<Gruppenseite
	titel="Produktvarianten"
	beschreibung="Fallen einzelne Varianten auf – bei ausreichender Fallzahl?"
	pfad="/api/varianten"
	dimension="produktvariante"
	kennungTitel="Variante"
	filterDimensionen={['schraubstelle', 'prozessgruppe']}
/>
