# AGENTS.md

Web-App zum Qualitäts- und Prozessmonitoring von Drehmomentverschraubungen (Vorderachsmontage): Import, Kennzahlen, Zeitreihen- und Gruppenanalyse, Alarme.

## Referenzdokumente (im Ordner `docs/`, bei Bedarf lesen)
- `docs/04_Finale_Hackathon_Aufgabe.md` – Pflichtumfang
- `docs/07_Datenbeschreibung.md` – Schema und fachliche Definitionen
- `docs/DESIGN_GUIDELINE_Studenten_V1_1.md` – verbindliche Gestaltungsvorgaben
- `docs/Hackathon_Schraubstellen.csv` – historische Referenzdaten (August)
- `docs/First_Analysis.md` – erste Datenanalyse: Normen, Kennzahlen, Auffälligkeiten, offene Rückfragen

## Stack
- Backend: Python, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic
- Datenbank: SQLite (`database.db` im Root)
- Frontend: SvelteKit, TypeScript
- API: HTTP/JSON, OpenAPI (von FastAPI erzeugt)
- Abhängigkeiten Python: venv + `backend/requirements.txt`
- Lint/Format: Ruff (Python), ESLint + Prettier (Frontend)

## Struktur
- `backend/` – Python-Backend
- `frontend/` – SvelteKit-App
- `docs/` – Referenzdokumente, historische CSV, Design-Guideline, Analysen
- `database.db` – SQLite-Datei im Root

## Architektur
- Fachlogik (Import, Validierung, Kennzahlen, Analyse, Alarme) nur im Backend. Frontend nur Darstellung; Filter im Frontend ersetzen keine Backend-Logik.
- Persistenz nur über die Datenbank, kein direktes Rendern von CSV.
- Backend in Schichten: `api/` (Router) → `services/` (Fachlogik) → `repositories/` (DB-Zugriff); `models/` (SQLAlchemy), `schemas/` (Pydantic).
- Router enthalten weder Fachlogik noch Queries.
- Nicht bauen: Benutzerverwaltung, SPS/MES-Anbindung, Cloud-/Hochverfügbarkeitsbetrieb.

## Daten
- CSV: Trennzeichen `;`, Dezimalkomma, UTF-8 mit BOM (`utf-8-sig`), Zeitstempel ISO-8601 ohne Zeitzone, 22 Spalten.
- Spalten: `production_timestamp, ingestion_batch, product_id, product_variant, fixture_carrier, screw_point_id, position_number, sequence_number, station, station_plc, description, status, plc_status, attempt_count, torque_min_nm, torque_max_nm, torque_actual_nm, torque_status, angle_min_deg, angle_max_deg, angle_actual_deg, angle_status`
- Als String speichern (führende Nullen): `status` (`10`/`00`), `plc_status` (`I`/`N`), `torque_status`, `angle_status` (`00`/`01`), `station_plc`, `fixture_carrier`, alle IDs.
- Lieferungen: August = historische Referenz (`ingestion_batch = historical_2026_08`). September folgt in drei chronologischen, nicht überlappenden Wellen.
- Eindeutiger Schlüssel einer Zeile: `product_id + screw_point_id + status`.
- Widersprüche zwischen Status-Feldern, Grenzwerten und `attempt_count` sind gewollt: unverändert importieren, nicht korrigieren oder verwerfen; die Auswertung erfolgt in der Analyselogik.

## Import
- Jeder Import ist ein Batch (Quelle, Zeitpunkt, `ingestion_batch`, Anzahl neu/Duplikat/Fehler) und wird persistiert.
- Idempotent über den eindeutigen Schlüssel: Doppelimporte erzeugen keine doppelten Zeilen, sondern werden gezählt und gemeldet.
- Validierung von Format und Typen; fehlerhafte Zeilen mit Grund protokollieren, nicht stillschweigend verwerfen.

## Fachliche Definitionen
- Schraubfall: `product_id + screw_point_id`
- `status = 10`: erster Versuch; `status = 00`: finales Ergebnis. Bei Erfolg im ersten Versuch sind beide Zeilen identisch.
- FTTQ: Anteil der Schraubfälle mit `status = 10` und `attempt_count == 1`
- Nacharbeit: `status = 10` und `attempt_count > 1`
- NOK: `plc_status = 'N'`
- Referenz: August-Daten. Änderungen immer gegenüber einer Referenz bewerten.

## Konventionen Backend
- Bezeichner deutsch, Umlaute ersetzt (ä→ae, ö→oe, ü→ue, ß→ss): `snake_case` für Variablen, Funktionen, Module, Tabellen, Spalten; `PascalCase` für Klassen. Ausnahme: CSV-Spaltennamen beim Einlesen wie geliefert.
- Endpunkte deutsch im Plural, z. B. `/schraubvorgaenge`.
- Type Hints überall.
- SQLAlchemy-2.0-Stil: `Mapped[...]`, `mapped_column()`, `select()`; keine Legacy-`Query`-API.
- Pydantic-Schemas getrennt von ORM-Modellen; jeder Endpunkt mit `response_model`.
- Schemaänderungen nur per Alembic-Migration, nie die Datenbank manuell ändern.
- Lokale `database.db` muss dem Alembic-Head entsprechen: vor Start, Test oder Debuggen `alembic current` prüfen und mit `alembic upgrade head` angleichen (nach Modell-/Schemaänderungen oder `git pull` zuerst migrieren). Ein veralteter Stand äußert sich als Laufzeitfehler wie `no such column: <tabelle>.<spalte>`.
- Kennzahlen liefern immer Wert, Fallzahl, Zeitraum und Referenzwert mit.
- Neue Pakete in `backend/requirements.txt` eintragen.

## Alarme
- Persistent in der Datenbank, mit: Titel, Schweregrad, Status, Erkennungszeitpunkt, Beginn/Zeitraum, Kontext (Schraubstelle bzw. Gruppe), Kennzahl, aktueller Wert, Referenzwert, Fallzahl, Begründung, mögliche Einflussfaktoren.
- Schweregrade: `Normal`, `Information`, `Warnung`, `Kritisch`, `Unbekannt`.
- Beobachtung und Interpretation getrennt speichern; Korrelation nicht als Ursache formulieren.
- Zusammengehörige Ereignisse zu einem Alarm zusammenfassen, keine Folgen nahezu identischer Einzelalarme.

## Konventionen Frontend
- TypeScript strikt, kein `any`.
- API-Typen aus `/openapi.json` mit `openapi-typescript` generieren; generierte Datei nicht von Hand bearbeiten, nach API-Änderungen neu erzeugen.
- Bezeichner deutsch, Umlaute ersetzt, `camelCase`; Felder aus der API so verwenden, wie sie generiert sind.
- Rendering-Modus (SPA oder SSR): _offen_

## Design (Kurzfassung, Details in `docs/DESIGN_GUIDELINE_Studenten_V1_1.md`)
- Farben: Akzent `#F6A900`, Text `#21282E`, Dunkelgrau `#42505C`, Mittelgrau `#6A7884`, Border `#D6DCE2`, Hintergrund `#E9E9EA`, Fläche `#FFFFFF`, sekundäre Fläche `#F3F6FA`.
- Status: Info `#0063B0` (Text weiß), Warnung `#FFCE0A` (Text `#21282E`), Normal `#6DAA2D` (Text `#21282E`), Kritisch `#DF0029` (Text weiß), Sonderkategorie `#662482` (Text weiß).
- Orange ist Akzent, nicht Warnung; nie weißer Text auf Orange. Rot nur für Fehler/Kritisch. Status nie nur über Farbe, immer mit Text oder Symbol.
- Schrift: `Inter, Verdana, Arial, sans-serif`, lokal, kein externes Font-CDN. Größen: 28/22/18 px Überschriften, 15 px Text, 14 px Tabelle, 13 px Caption. Zahlen mit `font-variant-numeric: tabular-nums`, rechtsbündig.
- Abstände im 4-px-Raster. Radien: Input/Button 4 px, Panel 8 px, Modal 12 px, Status-Pill rund.
- Light Theme, Desktop-Zielbild, kompakte Darstellung, keine dekorativen Effekte.
- Seiten: Qualitätsübersicht, Schraubstellenvergleich, zeitliche Analyse, Produktvarianten, Werkstückträger, Alarmübersicht, Alarmdetail, Datenstand/Importe.
- Diagramme: Titel, beschriftete Achsen, Einheit, Zeitraum, Legende, Fallzahl; Zeitreihen mit Referenz und technischen Grenzwerten. Statusfarben nicht als beliebige Diagrammfarben.
- Lade-, Leer- und Fehlerzustände eindeutig darstellen; keine Stacktraces in der Oberfläche.

## Befehle
- Python Lint: `ruff check .` (mit `--fix` für automatische Korrekturen)
- Python Format: `ruff format .`
- Frontend Lint / Format: `npm run lint` / `npm run format`
- Migration erstellen: `alembic revision --autogenerate -m "<beschreibung>"`
- Migration anwenden: `alembic upgrade head`
- Migrationsstand prüfen: `alembic current` (Soll-Stand: `alembic heads`)
- API-Typen erzeugen: `npx openapi-typescript http://localhost:8000/openapi.json -o <pfad>` (Pfad: _offen_)
- Backend / Frontend starten: _offen_
- Vor Abschluss einer Aufgabe Lint und Format für alle geänderten Teile ausführen.

## KI-Nutzung dokumentieren
- Nach jeder abgeschlossenen Aufgabe genau eine Zeile an `ki-usage.md` im Root anhängen (Datei anlegen, falls nicht vorhanden).
- Format: `- JJJJ-MM-TT HH:MM | <Werkzeug> | <Prompt, max. 1 Satz> | <Ergebnis, max. 1 Satz> | geprüft: offen`
- Keine Code-Ausschnitte, Diffs oder ausführlichen Erklärungen.

## Regeln
- Bei Unklarheiten oder Abweichungen von diesen Vorgaben erst fragen.
- Keine neuen Abhängigkeiten ohne Rückfrage.
- Nicht ungefragt committen oder pushen.
