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
from app.services.fehler import UngueltigeDatei
from app.services.schraubdaten_csv import upload_pruefen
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

    def datei_hochladen(self, dateiname: str, inhalt: bytes) -> str:
        """Validiert eine hochgeladene CSV und legt sie im Eingangsverzeichnis ab.

        Die Prüfung beschränkt sich auf das Dateiformat (Endung, UTF-8-BOM,
        Spaltenanzahl); die fachliche Prüfung der Zeilen bleibt dem Import überlassen.
        Liefert den Namen, unter dem die Datei abgelegt wurde.
        """
        beanstandungen = upload_pruefen(dateiname, inhalt)
        if beanstandungen:
            raise UngueltigeDatei("; ".join(beanstandungen))
        self._eingang_verzeichnis.mkdir(parents=True, exist_ok=True)
        ziel = _freier_dateiname(self._eingang_verzeichnis, Path(dateiname).name)
        ziel.write_bytes(inhalt)
        return ziel.name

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


def _freier_dateiname(verzeichnis: Path, dateiname: str) -> Path:
    """Liefert einen freien Dateinamen; vorhandene Dateien werden nicht überschrieben."""
    ziel = verzeichnis / dateiname
    if not ziel.exists():
        return ziel
    stamm, endung = ziel.stem, ziel.suffix
    zaehler = 1
    while ziel.exists():
        ziel = verzeichnis / f"{stamm}_{zaehler}{endung}"
        zaehler += 1
    return ziel
