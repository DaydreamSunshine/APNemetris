/**
 * Schmaler, typisierter Zugriff auf das Backend.
 *
 * Pfade und Antworttypen stammen aus der generierten `schema.d.ts`
 * (`npm run api:typen`). Ein Tippfehler im Pfad ist damit ein Compilerfehler.
 */
import type { components, paths } from './schema.d.ts';

export type Schemas = components['schemas'];

type Methode = 'get' | 'post';

type Antwort<P extends keyof paths, M extends Methode> =
	paths[P] extends Record<M, { responses: { 200: { content: { 'application/json': infer A } } } }>
		? A
		: never;

type PfadMit<M extends Methode> = {
	[P in keyof paths]: [Antwort<P, M>] extends [never] ? never : P;
}[keyof paths];

export class ApiFehler extends Error {
	constructor(
		readonly status: number | null,
		meldung: string
	) {
		super(meldung);
		this.name = 'ApiFehler';
	}
}

async function anfrage<T>(pfad: string, init?: RequestInit): Promise<T> {
	let antwort: Response;
	try {
		antwort = await fetch(pfad, init);
	} catch {
		throw new ApiFehler(null, 'Das Backend ist nicht erreichbar.');
	}
	if (!antwort.ok) {
		throw new ApiFehler(antwort.status, await fehlermeldungLesen(antwort));
	}
	return (await antwort.json()) as T;
}

async function fehlermeldungLesen(antwort: Response): Promise<string> {
	try {
		const inhalt: unknown = await antwort.json();
		if (typeof inhalt === 'object' && inhalt !== null && 'detail' in inhalt) {
			const detail = inhalt.detail;
			if (typeof detail === 'string') return detail;
		}
	} catch {
		// Antwort ohne JSON-Inhalt: allgemeine Meldung unten.
	}
	return `Die Anfrage ist fehlgeschlagen (HTTP ${antwort.status}).`;
}

export function apiGet<P extends PfadMit<'get'>>(pfad: P): Promise<Antwort<P, 'get'>> {
	return anfrage(pfad);
}

export function apiPost<P extends PfadMit<'post'>>(
	pfad: P,
	inhalt?: unknown
): Promise<Antwort<P, 'post'>> {
	return anfrage(pfad, {
		method: 'POST',
		headers: inhalt === undefined ? undefined : { 'Content-Type': 'application/json' },
		body: inhalt === undefined ? undefined : JSON.stringify(inhalt)
	});
}

export function fehlertext(fehler: unknown): string {
	return fehler instanceof ApiFehler ? fehler.message : 'Unerwarteter Fehler.';
}
