"""Zentrale Einstellungen. Überschreibbar per Umgebungsvariable."""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

BACKEND_VERZEICHNIS = Path(__file__).resolve().parent.parent
PROJEKT_VERZEICHNIS = BACKEND_VERZEICHNIS.parent
DATEN_VERZEICHNIS = BACKEND_VERZEICHNIS / "data"

# Obergrenze für einen einzelnen CSV-Upload; verhindert unbegrenztes Einlesen in den Speicher.
MAX_UPLOAD_BYTES_STANDARD = 50 * 1024 * 1024


@dataclass(frozen=True)
class Einstellungen:
    datenbank_url: str
    eingang_verzeichnis: Path
    max_upload_bytes: int = MAX_UPLOAD_BYTES_STANDARD


@lru_cache
def einstellungen_laden() -> Einstellungen:
    # Laut AGENTS.md liegt die SQLite-Datei im Projekt-Root.
    standard_db = f"sqlite:///{(PROJEKT_VERZEICHNIS / 'database.db').as_posix()}"
    return Einstellungen(
        datenbank_url=os.environ.get("DATENBANK_URL", standard_db),
        eingang_verzeichnis=Path(
            os.environ.get("EINGANG_VERZEICHNIS", DATEN_VERZEICHNIS / "eingang")
        ),
        max_upload_bytes=int(os.environ.get("MAX_UPLOAD_BYTES", str(MAX_UPLOAD_BYTES_STANDARD))),
    )
