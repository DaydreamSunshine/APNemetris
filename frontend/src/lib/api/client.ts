/**
 * Schmaler, typisierter Zugriff auf das Backend.
 *
 * Pfade, Query-Parameter und Antworttypen stammen aus der generierten `schema.d.ts`
 * (`npm run api:typen`). Ein Tippfehler im Pfad oder Parameter ist damit ein Compilerfehler.
 */
import type { components, paths } from './schema.d.ts';

export type Schemas = components['schemas'];

type Methode = 'get' | 'post' | 'patch';

type Operation<P extends keyof paths, M extends Methode> = paths[P][M];

type Antwort<P extends keyof paths, M extends Methode> =
	Operation<P, M> extends { responses: { 200: { content: { 'application/json': infer A } } } }
		? A
		: never;

type PfadMit<M extends Methode> = {
	[P in keyof paths]: [Antwort<P, M>] extends [never] ? never : P;
}[keyof paths];

export type Query<P extends keyof paths, M extends Methode = 'get'> =
	Operation<P, M> extends { parameters: { query?: infer Q } }
		? [Q] extends [never]
			? never
			: NonNullable<Q>
		: never;

type Pfadparameter<P extends keyof paths, M extends Methode> =
	Operation<P, M> extends { parameters: { path: infer Q } } ? Q : never;

type Inhalt<P extends keyof paths, M extends Methode> =
	Operation<P, M> extends { requestBody: { content: { 'application/json': infer B } } } ? B : never;

interface Optionen<P extends keyof paths, M extends Methode> {
	query?: Query<P, M>;
	pfad?: Pfadparameter<P, M>;
}

export class ApiFehler extends Error {
	constructor(
		readonly status: number | null,
		meldung: string
	) {
		super(meldung);
		this.name = 'ApiFehler';
	}
}

function urlBauen(pfad: string, pfadwerte?: unknown, query?: unknown): string {
	let url = pfad;
	for (const [name, wert] of Object.entries((pfadwerte ?? {}) as Record<string, unknown>)) {
		url = url.replace(
			`{${name}}`,
			encodeURIComponent(typeof wert === 'string' ? wert : JSON.stringify(wert))
		);
	}
	const suche = new URLSearchParams();
	for (const [name, wert] of Object.entries((query ?? {}) as Record<string, unknown>)) {
		if (wert === undefined || wert === null || wert === '') continue;
		suche.set(name, typeof wert === 'string' ? wert : JSON.stringify(wert));
	}
	const text = suche.toString();
	return text ? `${url}?${text}` : url;
}

async function anfrage<T>(url: string, init?: RequestInit): Promise<T> {
	let antwort: Response;
	try {
		antwort = await fetch(url, init);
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
			if (Array.isArray(detail)) return 'Ungültige Eingabe in den Filtern.';
		}
	} catch {
		// Antwort ohne JSON-Inhalt: allgemeine Meldung unten.
	}
	return `Die Anfrage ist fehlgeschlagen (HTTP ${antwort.status}).`;
}

export function apiGet<P extends PfadMit<'get'>>(
	pfad: P,
	optionen?: Optionen<P, 'get'>
): Promise<Antwort<P, 'get'>> {
	return anfrage(urlBauen(pfad, optionen?.pfad, optionen?.query));
}

function mitInhalt(methode: string, inhalt: unknown): RequestInit {
	return {
		method: methode,
		headers: inhalt === undefined ? undefined : { 'Content-Type': 'application/json' },
		body: inhalt === undefined ? undefined : JSON.stringify(inhalt)
	};
}

export function apiPost<P extends PfadMit<'post'>>(
	pfad: P,
	inhalt?: unknown
): Promise<Antwort<P, 'post'>> {
	return anfrage(pfad, mitInhalt('POST', inhalt));
}

export function apiUpload<P extends PfadMit<'post'>>(
	pfad: P,
	formulardaten: FormData
): Promise<Antwort<P, 'post'>> {
	// Kein Content-Type setzen: der Browser ergänzt die multipart-Grenze selbst.
	return anfrage(pfad, { method: 'POST', body: formulardaten });
}

export function apiPatch<P extends PfadMit<'patch'>>(
	pfad: P,
	optionen: Optionen<P, 'patch'> & { inhalt: Inhalt<P, 'patch'> }
): Promise<Antwort<P, 'patch'>> {
	return anfrage(urlBauen(pfad, optionen.pfad), mitInhalt('PATCH', optionen.inhalt));
}

export function fehlertext(fehler: unknown): string {
	return fehler instanceof ApiFehler ? fehler.message : 'Unerwarteter Fehler.';
}
