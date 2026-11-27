from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.importlauf import ImportStatus
from app.schemas.alarm import AlarmauswertungErgebnis


class ImportlaufLesen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dateiname: str
    pruefsumme: str
    importiert_am: datetime
    anzahl_zeilen: int
    status: ImportStatus
    ingestion_batch: str | None
    anzahl_neu: int
    anzahl_duplikate: int
    anzahl_fehler: int


class EingangErgebnis(BaseModel):
    """Ergebnis eines Durchlaufs über das Eingangsverzeichnis."""

    neu: list[ImportlaufLesen]
    anzahl_bereits_bekannt: int
    # Nach neuen Importen werden die Alarme ausgewertet (Schreibpfad der Analyse).
    alarme: AlarmauswertungErgebnis | None = None


class UploadErgebnis(BaseModel):
    """Bestätigung einer erfolgreich geprüften und abgelegten CSV-Datei."""

    dateiname: str
