"""Zentrale Einstellungen. Überschreibbar per Umgebungsvariable."""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

BACKEND_VERZEICHNIS = Path(__file__).resolve().parent.parent
DATEN_VERZEICHNIS = BACKEND_VERZEICHNIS / "data"


@dataclass(frozen=True)
class Einstellungen:
    datenbank_url: str
    eingang_verzeichnis: Path


@lru_cache
def einstellungen_laden() -> Einstellungen:
    standard_db = f"sqlite:///{(DATEN_VERZEICHNIS / 'schraubdaten.db').as_posix()}"
    return Einstellungen(
        datenbank_url=os.environ.get("DATENBANK_URL", standard_db),
        eingang_verzeichnis=Path(
            os.environ.get("EINGANG_VERZEICHNIS", DATEN_VERZEICHNIS / "eingang")
        ),
    )
