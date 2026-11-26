from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.importlauf import ImportStatus


class ImportlaufLesen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dateiname: str
    pruefsumme: str
    importiert_am: datetime
    anzahl_zeilen: int
    status: ImportStatus


class EingangErgebnis(BaseModel):
    """Ergebnis eines Durchlaufs über das Eingangsverzeichnis."""

    neu: list[ImportlaufLesen]
    anzahl_bereits_bekannt: int
