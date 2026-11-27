/** Analysebereiche der Hauptnavigation (Design-Guideline, Abschnitt 6). */
export const hauptnavigation = [
	{ pfad: '/', titel: 'Qualitätsübersicht' },
	{ pfad: '/schraubstellen', titel: 'Schraubstellen' },
	{ pfad: '/prozessgruppen', titel: 'Prozessgruppen' },
	{ pfad: '/zeitverlauf', titel: 'Zeitverlauf' },
	{ pfad: '/varianten', titel: 'Produktvarianten' },
	{ pfad: '/werkstuecktraeger', titel: 'Werkstückträger' },
	{ pfad: '/auffaelligkeiten', titel: 'Auffälligkeiten' },
	{ pfad: '/korrelationen', titel: 'Korrelationen' },
	{ pfad: '/alarme', titel: 'Alarme' },
	{ pfad: '/datenstand', titel: 'Datenstand' }
] as const;

export function istAktiv(pfad: string, aktuellerPfad: string): boolean {
	if (pfad === '/') return aktuellerPfad === '/';
	return aktuellerPfad === pfad || aktuellerPfad.startsWith(`${pfad}/`);
}
