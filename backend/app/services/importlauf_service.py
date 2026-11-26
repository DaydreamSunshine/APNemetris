"""Übernahme neuer Datenlieferungen.

Das Gerüst registriert Dateien nur (Prüfsumme, Zeilenzahl) und verhindert doppelte
Übernahme. Das eigentliche Einlesen und Validieren der Zeilen hängt vom Datenschema
ab und wird ab dem Kick-off in `_datei_uebernehmen` ergänzt.
"""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.importlauf import Importlauf, ImportStatus
from app.repositories.importlauf_repository import ImportlaufRepository

# Annahme bis zum Kick-off: Lieferungen kommen als CSV mit einer Kopfzeile.
DATEIMUSTER = "*.csv"


@dataclass(frozen=True)
class EingangDurchlauf:
    neu: list[Importlauf]
    anzahl_bereits_bekannt: int


class ImportlaufService:
    def __init__(self, session: Session, eingang_verzeichnis: Path) -> None:
        self._session = session
        self._repository = ImportlaufRepository(session)
        self._eingang_verzeichnis = eingang_verzeichnis

    def auflisten(self) -> Sequence[Importlauf]:
        return self._repository.alle()

    def eingang_verarbeiten(self) -> EingangDurchlauf:
        """Übernimmt jede Datei im Eingangsverzeichnis, deren Inhalt noch unbekannt ist."""
        bekannt = self._repository.bekannte_pruefsummen()
        neu: list[Importlauf] = []
        anzahl_bereits_bekannt = 0

        for datei in sorted(self._eingang_verzeichnis.glob(DATEIMUSTER)):
            inhalt = datei.read_bytes()
            pruefsumme = hashlib.sha256(inhalt).hexdigest()
            if pruefsumme in bekannt:
                anzahl_bereits_bekannt += 1
                continue
            bekannt.add(pruefsumme)
            neu.append(self._datei_uebernehmen(datei.name, inhalt, pruefsumme))

        self._session.commit()
        return EingangDurchlauf(neu=neu, anzahl_bereits_bekannt=anzahl_bereits_bekannt)

    def _datei_uebernehmen(self, dateiname: str, inhalt: bytes, pruefsumme: str) -> Importlauf:
        importlauf = Importlauf(
            dateiname=dateiname,
            pruefsumme=pruefsumme,
            anzahl_zeilen=_datenzeilen_zaehlen(inhalt),
            status=ImportStatus.REGISTRIERT.value,
        )
        self._repository.hinzufuegen(importlauf)
        # TODO Kick-off: Zeilen parsen, validieren und mit Bezug auf diesen Importlauf
        # speichern; danach Status auf IMPORTIERT bzw. FEHLERHAFT setzen.
        return importlauf


def _datenzeilen_zaehlen(inhalt: bytes) -> int:
    nicht_leer = sum(1 for zeile in inhalt.splitlines() if zeile.strip())
    return max(nicht_leer - 1, 0)  # ohne Kopfzeile
