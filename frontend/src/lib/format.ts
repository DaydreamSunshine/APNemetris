/** Einheitliche deutsche Formatierung für Zahlen und Zeitpunkte. */

const ganzzahlFormat = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 0 });
const zeitpunktFormat = new Intl.DateTimeFormat('de-DE', {
	dateStyle: 'medium',
	timeStyle: 'short'
});

export function ganzzahl(wert: number): string {
	return ganzzahlFormat.format(wert);
}

export function dezimal(wert: number, stellen = 2): string {
	return new Intl.NumberFormat('de-DE', {
		minimumFractionDigits: stellen,
		maximumFractionDigits: stellen
	}).format(wert);
}

/** Erwartet einen Anteil zwischen 0 und 1. */
export function prozent(anteil: number, stellen = 2): string {
	return `${dezimal(anteil * 100, stellen)} %`;
}

/** Erwartet einen ISO-Zeitpunkt mit Zeitzone, wie ihn die API liefert. */
export function zeitpunkt(iso: string): string {
	return zeitpunktFormat.format(new Date(iso));
}
