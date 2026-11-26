"""Engine, Session-Fabrik und Session-Abhängigkeit für FastAPI."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.konfiguration import einstellungen_laden


def engine_erstellen(datenbank_url: str, **optionen: Any) -> Engine:  # noqa: ANN401
    url = make_url(datenbank_url)
    ist_sqlite = url.get_backend_name() == "sqlite"

    if ist_sqlite:
        optionen.setdefault("connect_args", {"check_same_thread": False})
        if url.database and url.database != ":memory:":
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(url, **optionen)

    if ist_sqlite:

        @event.listens_for(engine, "connect")
        def sqlite_einrichten(dbapi_verbindung: Any, _: Any) -> None:  # noqa: ANN401
            cursor = dbapi_verbindung.cursor()
            # SQLite prüft Fremdschlüssel nur, wenn es pro Verbindung eingeschaltet wird.
            cursor.execute("PRAGMA foreign_keys=ON")
            # WAL: Lesen blockiert nicht, während ein Import schreibt.
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


engine = engine_erstellen(einstellungen_laden().datenbank_url)
SessionFabrik = sessionmaker(bind=engine, expire_on_commit=False)


def session_bereitstellen() -> Iterator[Session]:
    with SessionFabrik() as session:
        yield session


def datenbank_erreichbar(session: Session) -> bool:
    try:
        session.execute(text("SELECT 1"))
    except Exception:
        return False
    return True
