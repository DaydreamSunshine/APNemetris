"""Importiert eine Schraubdaten-CSV in die Datenbank.

Aufruf aus `backend/`:
    python -m app.kommandos.schraubdaten_importieren ../docs/Hackathon_Schraubstellen.csv

Die Datenbank muss vorher migriert sein (`alembic upgrade head`). Nach einem neuen
Import werden die Alarme ausgewertet (Regelkatalog, gebündelt und dedupliziert).
"""

import argparse
import sys
from pathlib import Path

from app.datenbank import SessionFabrik
from app.models.importlauf import ImportStatus
from app.services.alarm_service import AlarmService
from app.services.schraubdaten_import_service import (
    DatenbankNichtMigriert,
    SchraubdatenImportService,
)

MAX_ANGEZEIGTE_MELDUNGEN = 10


def main(argumente: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Schraubdaten-CSV importieren")
    parser.add_argument("datei", type=Path, help="Pfad zur CSV-Datei")
    datei: Path = parser.parse_args(argumente).datei

    if not datei.is_file():
        print(f"Datei nicht gefunden: {datei}", file=sys.stderr)
        return 2

    with SessionFabrik() as session:
        try:
            ergebnis = SchraubdatenImportService(session).datei_importieren(
                datei.name, datei.read_bytes()
            )
        except DatenbankNichtMigriert as fehler:
            print(fehler, file=sys.stderr)
            return 3
        alarme = None if ergebnis.bereits_importiert else AlarmService(session).auswerten()

    lauf = ergebnis.importlauf
    if ergebnis.bereits_importiert:
        zeitpunkt = f"{lauf.importiert_am:%Y-%m-%d %H:%M} UTC"
        print(
            f"Datei mit identischem Inhalt bereits importiert "
            f"(Importlauf #{lauf.id}, {lauf.dateiname}, {zeitpunkt}). Keine Änderung."
        )
        return 0

    print(f"Importlauf #{lauf.id}: {lauf.dateiname} – Status {lauf.status}")
    print(f"  ingestion_batch: {lauf.ingestion_batch or '–'}")
    print(f"  Datenzeilen:     {lauf.anzahl_zeilen} (alle in schraubdaten_rohzeilen)")
    print(f"  neu:             {lauf.anzahl_neu}")
    print(f"  Duplikate:       {lauf.anzahl_duplikate}")
    print(f"  Fehler:          {lauf.anzahl_fehler}")
    hinweise = sum(1 for m in ergebnis.meldungen if m.zeile_uebernommen)
    print(f"  Hinweise:        {hinweise}")
    for meldung in ergebnis.meldungen[:MAX_ANGEZEIGTE_MELDUNGEN]:
        print(f"    Zeile {meldung.zeilennummer}: {meldung.grund}")
    if len(ergebnis.meldungen) > MAX_ANGEZEIGTE_MELDUNGEN:
        rest = len(ergebnis.meldungen) - MAX_ANGEZEIGTE_MELDUNGEN
        print(f"    … {rest} weitere, siehe Tabelle import_fehler")
    if alarme is not None:
        print(
            f"  Alarme (Regelwerk {alarme.regelwerk_version}): {alarme.neu} neu, "
            f"{alarme.aktualisiert} aktualisiert, {alarme.unveraendert} unverändert"
        )
    return 1 if lauf.status == ImportStatus.FEHLERHAFT.value else 0


if __name__ == "__main__":
    sys.exit(main())
