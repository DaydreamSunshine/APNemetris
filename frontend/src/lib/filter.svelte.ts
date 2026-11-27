/**
 * Gemeinsamer Analysekontext aller Analyseseiten (Fenster, Vergleichsbasis, Dimensionen).
 *
 * Der Filter grenzt nur ein, was das Backend auswertet; gerechnet wird ausschließlich dort.
 */
import type { Schemas } from '#lib/api/client.ts';

export type Basis = Schemas['Basis'];

interface Analysefilter {
	von: string;
	bis: string;
	basis: Basis;
	schraubstelle: string;
	prozessgruppe: string;
	produktvariante: string;
	werkstuecktraeger: string;
}

const standard: Analysefilter = {
	von: '',
	bis: '',
	basis: 'gesamt',
	schraubstelle: '',
	prozessgruppe: '',
	produktvariante: '',
	werkstuecktraeger: ''
};

export const analysefilter = $state<Analysefilter>({ ...standard });

export const basisText: Record<Basis, string> = {
	gesamt: 'Gesamtbestand',
	rest: 'Rest (außerhalb Fenster)',
	vorher: 'Alles davor (rollierend)',
	historisch: 'Historisch (August)',
	beste_nok: 'Beste Woche (NOK-Rate)',
	schlechteste_nok: 'Schlechteste Woche (NOK-Rate)',
	beste_fttq: 'Beste Woche (FTTQ)',
	schlechteste_fttq: 'Schlechteste Woche (FTTQ)'
};

export function filterZuruecksetzen(): void {
	Object.assign(analysefilter, standard);
}

export function istAktiv(): boolean {
	return (Object.keys(standard) as (keyof Analysefilter)[]).some(
		(k) => analysefilter[k] !== standard[k]
	);
}

/** Query-Parameter für das Backend; leere Werte werden weggelassen. */
export function filterQuery(ohneBasis = false): {
	von?: string;
	bis?: string;
	basis?: Basis;
	schraubstelle?: string;
	prozessgruppe?: string;
	produktvariante?: string;
	werkstuecktraeger?: string;
} {
	const f = analysefilter;
	return {
		von: f.von || undefined,
		bis: f.bis || undefined,
		basis: ohneBasis ? undefined : f.basis,
		schraubstelle: f.schraubstelle || undefined,
		prozessgruppe: f.prozessgruppe || undefined,
		produktvariante: f.produktvariante || undefined,
		werkstuecktraeger: f.werkstuecktraeger || undefined
	};
}
