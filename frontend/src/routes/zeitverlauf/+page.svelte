<script lang="ts">
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
</script>

<Seitenkopf
	titel="Zeitliche Analyse"
	beschreibung="Verändern sich Qualität, Drehmoment oder Drehwinkel im Zeitverlauf?"
/>

<Panel titel="Zeitreihen">
	<Hinweis
		art="leer"
		titel="Noch nicht umgesetzt"
		text="Dieser Bereich wird nach dem Kick-off gefüllt, sobald Aufgabenstellung und Datenschema vorliegen."
	/>
</Panel>
