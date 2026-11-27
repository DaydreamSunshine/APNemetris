import { fehlertext } from '#lib/api/client.ts';

/**
 * Lade-, Fehler- und Datenzustand einer Backend-Abfrage.
 * Veraltete Antworten (Filter hat sich inzwischen geändert) werden verworfen.
 */
export class Abfrage<T> {
	daten = $state<T | null>(null);
	laedt = $state(false);
	fehler = $state<string | null>(null);
	#nummer = 0;
	#letzte: (() => Promise<T>) | null = null;

	async laden(holen: () => Promise<T>): Promise<void> {
		const nummer = ++this.#nummer;
		this.#letzte = holen;
		this.laedt = true;
		this.fehler = null;
		try {
			const daten = await holen();
			if (nummer === this.#nummer) this.daten = daten;
		} catch (e) {
			if (nummer === this.#nummer) this.fehler = fehlertext(e);
		} finally {
			if (nummer === this.#nummer) this.laedt = false;
		}
	}

	erneut = (): void => {
		if (this.#letzte) void this.laden(this.#letzte);
	};
}
