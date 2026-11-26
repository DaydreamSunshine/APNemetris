<script lang="ts">
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
</script>

<Seitenkopf
	titel="Werkstückträgeranalyse"
	beschreibung="Treten Effekte bei bestimmten Werkstückträgern gehäuft auf?"
/>

<Panel titel="Werkstückträger">
	<Hinweis
		art="leer"
		titel="Noch nicht umgesetzt"
		text="Dieser Bereich wird nach dem Kick-off gefüllt, sobald Aufgabenstellung und Datenschema vorliegen."
	/>
</Panel>
