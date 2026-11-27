<script lang="ts">
	import Gruppenseite from '#lib/komponenten/Gruppenseite.svelte';
</script>

<Gruppenseite
	titel="Prozessgruppen"
	beschreibung="Wie unterscheiden sich die Stationen (logische Prozessgruppen)?"
	pfad="/api/prozessgruppen"
	dimension="prozessgruppe"
	kennungTitel="Station"
	filterDimensionen={['produktvariante', 'werkstuecktraeger']}
/>
