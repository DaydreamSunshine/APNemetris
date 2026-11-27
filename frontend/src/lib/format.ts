/** Einheitliche deutsche Formatierung für Zahlen und Zeitpunkte. */

const ganzzahlFormat = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 0 });
const zeitpunktFormat = new Intl.DateTimeFormat('de-DE', {
	dateStyle: 'medium',
	timeStyle: 'short'
});
const datumFormat = new Intl.DateTimeFormat('de-DE', {
	day: '2-digit',
	month: '2-digit',
	year: 'numeric'
});

export const STRICH = '–';

export function ganzzahl(wert: number): string {
	return ganzzahlFormat.format(wert);
}

export function dezimal(wert: number, stellen = 2): string {
	return new Intl.NumberFormat('de-DE', {
		minimumFractionDigits: stellen,
		maximumFractionDigits: stellen
	}).format(wert);
}

/** Wie `dezimal`, aber mit Strich für fehlende Werte. */
export function zahl(wert: number | null | undefined, stellen = 2): string {
	return wert === null || wert === undefined ? STRICH : dezimal(wert, stellen);
}

/** Erwartet einen Anteil zwischen 0 und 1. */
export function prozent(anteil: number | null | undefined, stellen = 2): string {
	return anteil === null || anteil === undefined ? STRICH : `${dezimal(anteil * 100, stellen)} %`;
}

/** Differenz zweier Anteile in Prozentpunkten mit Vorzeichen. */
export function prozentpunkte(differenz: number | null | undefined): string {
	if (differenz === null || differenz === undefined) return STRICH;
	const vorzeichen = differenz > 0 ? '+' : differenz < 0 ? '−' : '±';
	return `${vorzeichen}${dezimal(Math.abs(differenz) * 100, 2)} pp`;
}

/** Wert passend zur Einheit, wie sie das Backend liefert ("Anteil", "°", "Nm", …). */
export function wertMitEinheit(wert: number | null | undefined, einheit: string): string {
	if (wert === null || wert === undefined) return STRICH;
	if (einheit === 'Anteil') return prozent(wert);
	if (einheit === '°' || einheit === 'Nm') return `${dezimal(wert, 2)} ${einheit}`;
	if (Number.isInteger(wert)) return `${ganzzahl(wert)} ${einheit}`;
	return `${dezimal(wert, 1)} ${einheit}`;
}

/** Erwartet einen ISO-Zeitpunkt mit Zeitzone, wie ihn die API liefert. */
export function zeitpunkt(iso: string): string {
	return zeitpunktFormat.format(new Date(iso));
}

/** Datum eines Produktionszeitpunkts (Ortszeit der Anlage, ohne Zeitzone geliefert). */
export function datum(iso: string | null | undefined): string {
	if (!iso) return STRICH;
	return datumFormat.format(new Date(iso.length === 10 ? `${iso}T00:00:00` : iso));
}

export function zeitraum(von: string | null | undefined, bis: string | null | undefined): string {
	if (!von || !bis) return 'kein Zeitraum';
	const a = datum(von);
	const b = datum(bis);
	return a === b ? a : `${a}–${b}`;
}
