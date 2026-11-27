# Schraubprozessdaten-Analyse

Grundgerüst für den Advanced Programming Hackathon: Datenbank (SQLite), Python-Backend (FastAPI)
und Web-Oberfläche (SvelteKit) als ein zusammenhängendes System. Arbeitsregeln stehen in
[`AGENTS.md`](AGENTS.md).

## Voraussetzungen

- Python 3.11 oder neuer
- Node.js 22 oder neuer

## Einrichten (einmalig)

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head             # legt die Datenbank an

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

Dateien nach `backend/data/eingang/` legen und auf der Seite **Datenstand** „Eingang verarbeiten“
wählen. Jede Datei wird über ihre Prüfsumme genau einmal übernommen und dabei validiert,
inkrementell übernommen und duplikatfrei verarbeitet (`backend/app/services/importlauf_service.py`).

## Analyse und Alarme

Die Auswertung folgt [`docs/Analysekonzept.md`](docs/Analysekonzept.md): deterministisch,
request-getrieben, mit versioniertem Regelwerk (Seite **Regelwerk** bzw. `GET /api/regelwerk`).
Alarme entstehen nach jedem neuen Import automatisch (je Datenwelle gegen alle Daten davor);
manuell über **Alarme → Alarme neu auswerten** oder `POST /api/alarme/auswerten`.
Die API ist unter http://localhost:8000/docs dokumentiert.

Import per Kommandozeile (wertet anschließend die Alarme aus):

```bash
cd backend
python -m app.kommandos.schraubdaten_importieren ../docs/Hackathon_Wave_1_Schraubstellen.csv
```

## Nach einer API-Änderung

```bash
cd frontend
npm run api:typen    # Backend muss laufen
```

## Prüfen

```bash
cd backend && pytest && ruff check . && ruff format --check .
cd frontend && npm run check && npm run lint
```

## Datenbank zurücksetzen

`backend/data/schraubdaten.db` löschen (samt `-wal`/`-shm`), dann `alembic upgrade head`.
