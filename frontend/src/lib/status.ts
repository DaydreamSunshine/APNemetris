import type { Schemas } from '#lib/api/client.ts';

export type Statusstufe = 'normal' | 'information' | 'warnung' | 'kritisch' | 'unbekannt';

export type Schweregrad = Schemas['Schweregrad'];

export const schweregradStufe: Record<Schweregrad, Statusstufe> = {
	Normal: 'normal',
	Information: 'information',
	Warnung: 'warnung',
	Kritisch: 'kritisch',
	Unbekannt: 'unbekannt'
};

export const schweregrade: Schweregrad[] = [
	'Kritisch',
	'Warnung',
	'Information',
	'Unbekannt',
	'Normal'
];

export const alarmstatusText: Record<Schemas['AlarmStatus'], string> = {
	offen: 'Offen',
	in_bearbeitung: 'In Bearbeitung',
	erledigt: 'Erledigt'
};

export const bewertungStufe: Record<Schemas['Bewertung'], Statusstufe> = {
	gut: 'normal',
	schlecht: 'kritisch',
	warnung: 'warnung',
	hinweis: 'information'
};

export const bewertungText: Record<Schemas['Bewertung'], string> = {
	gut: 'gut',
	schlecht: 'schlecht',
	warnung: 'Warnung',
	hinweis: 'Hinweis'
};

export const kontextTypText: Record<string, string> = {
	gesamt: 'Gesamt',
	schraubstelle: 'Schraubstelle',
	prozessgruppe: 'Prozessgruppe',
	produktvariante: 'Variante',
	werkstuecktraeger: 'Werkstückträger'
};

/** Bewertung einer Gruppe im Vergleich – bewusst nicht als Alarm formuliert. */
export const gruppenstatusText: Record<Schweregrad, string> = {
	Normal: 'unauffällig',
	Information: 'besser',
	Warnung: 'auffällig',
	Kritisch: 'stark auffällig',
	Unbekannt: 'unsicher'
};

export const gruppenstatusSymbol: Record<Schweregrad, string> = {
	Normal: '✓',
	Information: '+',
	Warnung: '!',
	Kritisch: '✕',
	Unbekannt: '?'
};
