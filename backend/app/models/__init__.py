"""Alle Modelle hier importieren, damit Alembic sie über Basis.metadata findet."""

from app.models.alarm import Alarm, AlarmStatus, Schweregrad
from app.models.basis import Basis
from app.models.importlauf import (
    ImportFehler,
    Importlauf,
    ImportStatus,
    SchraubdatenRohzeile,
    Verarbeitung,
)
from app.models.produktion import Produkt, Schraubfall, Schraubvorgang
from app.models.stammdaten import (
    Produktvariante,
    Prozessgruppe,
    ProzessgruppenZuordnung,
    Schraubstelle,
    SchraubstellenKonfiguration,
    Station,
    Werkstuecktraeger,
)

__all__ = [
    "Alarm",
    "AlarmStatus",
    "Basis",
    "ImportFehler",
    "ImportStatus",
    "Importlauf",
    "Produkt",
    "Produktvariante",
    "Prozessgruppe",
    "ProzessgruppenZuordnung",
    "SchraubdatenRohzeile",
    "Schraubfall",
    "Schraubstelle",
    "SchraubstellenKonfiguration",
    "Schraubvorgang",
    "Schweregrad",
    "Station",
    "Verarbeitung",
    "Werkstuecktraeger",
]
