import { Abfrage } from '#lib/abfrage.svelte.ts';
import { apiGet, type Schemas } from '#lib/api/client.ts';

/** Filterlisten aus den vorhandenen Daten; einmal geladen, nach Importen erneuert. */
export const auswahl = new Abfrage<Schemas['Auswahlwerte']>();

export function auswahlLaden(erzwingen = false): void {
	if (erzwingen || (auswahl.daten === null && !auswahl.laedt)) {
		void auswahl.laden(() => apiGet('/api/auswahlwerte'));
	}
}
