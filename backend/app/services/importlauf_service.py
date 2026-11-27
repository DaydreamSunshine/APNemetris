"""Übernahme neuer Datenlieferungen aus dem Eingangsverzeichnis.

Der Service bindet den API-Pfad an den vollständigen Import: jede Datei wird über
`SchraubdatenImportService.datei_importieren` validiert, inkrementell übernommen und
duplikatfrei verarbeitet. Eine Datei mit bereits bekannter Prüfsumme wird nicht erneut
verarbeitet, sondern gezählt. Wurde mindestens eine Datei neu übernommen, wertet der
Service anschließend den Regelkatalog aus und persistiert die Alarme.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.importlauf import Importlauf
from app.repositories.importlauf_repository import ImportlaufRepository
from app.schemas.alarm import AlarmauswertungErgebnis
from app.services.alarm_service import AlarmService
from app.services.schraubdaten_import_service import SchraubdatenImportService

# Lieferungen kommen als CSV mit einer Kopfzeile.
DATEIMUSTER = "*.csv"


@dataclass(frozen=True)
class EingangDurchlauf:
    neu: list[Importlauf]
    anzahl_bereits_bekannt: int
    alarme: AlarmauswertungErgebnis | None = None


class ImportlaufService:
    def __init__(self, session: Session, eingang_verzeichnis: Path) -> None:
        self._repository = ImportlaufRepository(session)
        self._eingang_verzeichnis = eingang_verzeichnis
        self._import = SchraubdatenImportService(session)
        self._alarme = AlarmService(session)

    def auflisten(self) -> Sequence[Importlauf]:
        return self._repository.alle()

    def eingang_verarbeiten(self) -> EingangDurchlauf:
        """Übernimmt jede Datei im Eingangsverzeichnis, deren Inhalt noch unbekannt ist.

        Jede neue Datei durchläuft den vollen Import: Validierung der Zeilen,
        inkrementelle Übernahme und Duplikaterkennung über Prüfsumme und eindeutigen
        Schlüssel. Bekannte Inhalte werden nur gezählt, nicht erneut verarbeitet.
        """
        neu: list[Importlauf] = []
        anzahl_bereits_bekannt = 0

        for datei in sorted(self._eingang_verzeichnis.glob(DATEIMUSTER)):
            ergebnis = self._import.datei_importieren(datei.name, datei.read_bytes())
            if ergebnis.bereits_importiert:
                anzahl_bereits_bekannt += 1
            else:
                neu.append(ergebnis.importlauf)

        alarme = self._alarme.auswerten() if neu else None
        return EingangDurchlauf(
            neu=neu, anzahl_bereits_bekannt=anzahl_bereits_bekannt, alarme=alarme
        )
