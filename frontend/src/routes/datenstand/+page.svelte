<script lang="ts">
	import { onMount } from 'svelte';
	import { apiGet, apiPost, fehlertext, type Schemas } from '#lib/api/client.ts';
	import { ganzzahl, zeitpunkt } from '#lib/format.ts';
	import Hinweis from '#lib/komponenten/Hinweis.svelte';
	import Panel from '#lib/komponenten/Panel.svelte';
	import Seitenkopf from '#lib/komponenten/Seitenkopf.svelte';
	import StatusPill, { type Statusstufe } from '#lib/komponenten/StatusPill.svelte';

	type Importlauf = Schemas['ImportlaufLesen'];

	const statusstufen: Record<Schemas['ImportStatus'], Statusstufe> = {
		registriert: 'information',
		importiert: 'normal',
		fehlerhaft: 'kritisch'
	};
	const statustexte: Record<Schemas['ImportStatus'], string> = {
		registriert: 'Registriert',
		importiert: 'Importiert',
		fehlerhaft: 'Fehlerhaft'
	};

	let importlaeufe = $state<Importlauf[]>([]);
	let laedt = $state(true);
	let verarbeitet = $state(false);
	let fehler = $state<string | null>(null);
	let rueckmeldung = $state<string | null>(null);

	async function laden(): Promise<void> {
		laedt = true;
		fehler = null;
		try {
			importlaeufe = await apiGet('/api/importlaeufe');
		} catch (e) {
			fehler = fehlertext(e);
		} finally {
			laedt = false;
		}
	}

	async function eingangVerarbeiten(): Promise<void> {
		verarbeitet = true;
		fehler = null;
		rueckmeldung = null;
		try {
			const ergebnis = await apiPost('/api/importlaeufe/eingang-verarbeiten');
			rueckmeldung = `${ganzzahl(ergebnis.neu.length)} neue Datei(en) übernommen, ${ganzzahl(ergebnis.anzahl_bereits_bekannt)} bereits bekannt.`;
			importlaeufe = await apiGet('/api/importlaeufe');
		} catch (e) {
			fehler = fehlertext(e);
		} finally {
			verarbeitet = false;
		}
	}

	onMount(laden);
</script>

<Seitenkopf
	titel="Datenstand"
	beschreibung="Welche Datenlieferungen sind in der Datenbank und wann wurden sie übernommen?"
>
	{#snippet aktionen()}
		<button class="knopf knopf-primaer" onclick={eingangVerarbeiten} disabled={verarbeitet}>
			{verarbeitet ? 'Wird verarbeitet …' : 'Eingang verarbeiten'}
		</button>
	{/snippet}
</Seitenkopf>

{#if rueckmeldung}
	<p role="status">{rueckmeldung}</p>
{/if}

<Panel titel="Importierte Datenwellen">
	{#if laedt}
		<Hinweis art="laden" titel="Importläufe werden geladen" />
	{:else if fehler}
		<Hinweis
			art="fehler"
			titel={fehler}
			text="Prüfe, ob das Backend läuft, und versuche es dann erneut."
		>
			<button class="knopf" onclick={laden}>Erneut versuchen</button>
		</Hinweis>
	{:else if importlaeufe.length === 0}
		<Hinweis
			art="leer"
			titel="Noch keine Daten übernommen"
			text="Lege Dateien in backend/data/eingang ab und wähle „Eingang verarbeiten“."
		/>
	{:else}
		<table class="tabelle">
			<thead>
				<tr>
					<th class="zahl">Nr.</th>
					<th>Datei</th>
					<th>Übernommen am</th>
					<th class="zahl">Datenzeilen</th>
					<th>Status</th>
					<th>Prüfsumme (SHA-256)</th>
				</tr>
			</thead>
			<tbody>
				{#each importlaeufe as lauf (lauf.id)}
					<tr>
						<td class="zahl">{lauf.id}</td>
						<td>{lauf.dateiname}</td>
						<td>{zeitpunkt(lauf.importiert_am)}</td>
						<td class="zahl">{ganzzahl(lauf.anzahl_zeilen)}</td>
						<td>
							<StatusPill stufe={statusstufen[lauf.status]} text={statustexte[lauf.status]} />
						</td>
						<td class="mono" title={lauf.pruefsumme}>{lauf.pruefsumme.slice(0, 12)}…</td>
					</tr>
				{/each}
			</tbody>
		</table>
		<p class="hilfetext fuss">
			{ganzzahl(importlaeufe.length)}
			{importlaeufe.length === 1 ? 'Importlauf' : 'Importläufe'} · neueste zuerst
		</p>
	{/if}
</Panel>

<style>
	.fuss {
		margin-top: var(--abstand-3);
	}
</style>
