from datetime import datetime
from enum import StrEnum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.basis import Basis, UtcZeitpunkt, jetzt_utc


class ImportStatus(StrEnum):
    REGISTRIERT = "registriert"  # Datei bekannt, Zeilen noch nicht übernommen
    IMPORTIERT = "importiert"
    FEHLERHAFT = "fehlerhaft"


class Importlauf(Basis):
    """Eine übernommene Datenlieferung ("Datenwelle")."""

    __tablename__ = "importlaeufe"

    id: Mapped[int] = mapped_column(primary_key=True)
    dateiname: Mapped[str] = mapped_column(String(255))
    # SHA-256 des Dateiinhalts: dieselbe Lieferung wird nie doppelt übernommen.
    pruefsumme: Mapped[str] = mapped_column(String(64), unique=True)
    importiert_am: Mapped[datetime] = mapped_column(UtcZeitpunkt(), default=jetzt_utc)
    anzahl_zeilen: Mapped[int]
    status: Mapped[str] = mapped_column(String(32), default=ImportStatus.REGISTRIERT.value)
