<script lang="ts">
	import { resolve } from '$app/paths';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import type { PageProps } from './$types';

	let { params }: PageProps = $props();
</script>

<Seitenkopf titel="Alarm {params.id}" beschreibung="Referenz, Evidenz und Begründung des Alarms.">
	{#snippet aktionen()}
		<a class="knopf" href={resolve('/alarme')}>Zur Alarmübersicht</a>
	{/snippet}
</Seitenkopf>

<Panel titel="Alarmdetail">
	<Hinweis
		art="leer"
		titel="Noch nicht umgesetzt"
		text="Hier stehen später Beginn, betroffene Gruppe, Kennzahl, Referenzwert, Fallzahl und Begründung – getrennt nach Beobachtung und Interpretation."
	/>
</Panel>
