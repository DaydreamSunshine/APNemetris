# Schraubprozessdaten-Analyse

Qualitäts- und Prozessmonitoring von Drehmomentverschraubungen (Vorderachsmontage): Import,
Kennzahlen, Zeitreihen- und Gruppenanalyse, persistente Alarme. Datenbank (SQLite), Python-Backend
(FastAPI) und Web-Oberfläche (SvelteKit) als ein zusammenhängendes System. Arbeitsregeln stehen in
[`AGENTS.md`](AGENTS.md), das Fachkonzept in [`docs/Analysekonzept.md`](docs/Analysekonzept.md).

## Voraussetzungen

- Python 3.11 oder neuer
- Node.js 22 oder neuer

## Struktur

- `backend/` – FastAPI-Backend (`api/` → `services/` → `repositories/`, `models/`, `schemas/`, `alembic/`)
- `frontend/` – SvelteKit-App (SPA, kein SSR)
- `docs/` – Aufgabenstellung, Datenbeschreibung, Design-Guideline, Analysen, Referenz-CSVs
- `database.db` – SQLite-Datei im Root (lokal, per `.gitignore` ausgenommen)

## Einrichten (einmalig)

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head             # legt die Datenbank an bzw. bringt sie auf den Head

# Frontend
cd ../frontend
npm install
```

## Starten

Zwei Terminals:

```bash
# Terminal 1 – Backend auf http://localhost:8000 (API-Doku: /docs)
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload

# Terminal 2 – Oberfläche auf http://localhost:5173
cd frontend
npm run dev
```

Oben rechts in der Oberfläche steht, ob das Backend erreichbar ist.

## Neue Daten übernehmen

Zwei Wege, beide über die Seite **Datenstand**:

- **CSV-Upload im Browser**: Datei per Drag & Drop hochladen (wird validiert und abgelegt) und
  dann „Eingang verarbeiten“ wählen.
- **Eingangsverzeichnis**: Dateien nach `backend/data/eingang/` legen und „Eingang verarbeiten“
  wählen (bzw. `POST /api/importlaeufe/eingang-verarbeiten`).

Jeder Import ist ein persistierter Batch. Verarbeitet wird über die Datei-Prüfsumme (SHA-256) genau
einmal und zeilenweise idempotent über den Schlüssel `product_id + screw_point_id + status`.
Doppelimporte und Fehler werden gezählt und gemeldet, fehlerhafte Zeilen mit Grund protokolliert.
CSV-Format: `;`-getrennt, Dezimalkomma, UTF-8 mit BOM, ISO-8601-Zeitstempel ohne Zeitzone, 22 Spalten.

Im Repository liegen Referenzdaten in `docs/`: August als historische Referenz
(`Hackathon_Schraubstellen.csv`) sowie die Wellen `Hackathon_Wave_1…6_Schraubstellen.csv`.

## Analyse und Alarme

Die Auswertung ist deterministisch und request-getrieben, mit versioniertem Regelwerk (Seite
**Regelwerk** bzw. `GET /api/regelwerk`). In der Oberfläche wird der Datenbestand als ein Datensatz
behandelt und über **Von–Bis** gefiltert; als Referenz stehen Gesamtbestand, Rest, „alles davor“,
historische Lieferung sowie die **beste/schlechteste Woche** nach NOK-Rate oder FTTQ zur Auswahl.

Alarme entstehen nach jedem neuen Import automatisch (je Importzeitraum gegen alle Daten davor) und
sind persistent. Fehlerklassen tragen Codes `A-00…A-09`; Zeitangaben („Ersterkennung“/„Zuletzt
aktualisiert“) stammen aus den Zeitstempeln der betroffenen Fehlerzeilen in den Produktionsdaten.
Die Alarmübersicht zeigt Kritisch und Warnung; Informationen stehen in einem eigenen Abschnitt.
Manuell auswerten über **Alarme → Alarme neu auswerten** oder `POST /api/alarme/auswerten`.

Import per Kommandozeile (wertet anschließend die Alarme aus):

```bash
cd backend
python -m app.kommandos.schraubdaten_importieren ../docs/Hackathon_Wave_1_Schraubstellen.csv
```

## Oberfläche

Qualitätsübersicht, Schraubstellenvergleich, Prozessgruppen (Stationen), Produktvarianten,
Werkstückträger, zeitliche Analyse, Auffälligkeiten, Korrelationen, Alarmübersicht, Alarmdetail,
Datenstand/Importe und Regelwerk. Gemeinsame Filterleiste (Von–Bis, Dimensionen, Vergleichsbasis);
Gruppentabellen mit aufklappbarer Detailzeile und Drilldown je Erstversuch; Diagramme mit Referenz-,
Median- und technischen Grenzlinien.

## Nach einer API-Änderung

```bash
cd frontend
npm run api:typen    # Backend muss laufen; erzeugt src/lib/api/schema.d.ts
```

## Prüfen

```bash
cd backend && pytest && ruff check . && ruff format --check .
cd frontend && npm run check && npm run lint
```

## Datenbank

Die lokale `database.db` (im Root) muss dem Alembic-Head entsprechen. Nach Modell- oder
Schemaänderungen bzw. `git pull` zuerst migrieren; ein veralteter Stand äußert sich als Laufzeitfehler
wie `no such column`:

```bash
cd backend
alembic current      # Stand prüfen (Soll: alembic heads)
alembic upgrade head # auf den Head bringen
```

Zurücksetzen: `database.db` (samt `-wal`/`-shm`) im Root löschen, dann `alembic upgrade head`.
