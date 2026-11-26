from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.datenbank import engine_erstellen, session_bereitstellen
from app.konfiguration import Einstellungen, einstellungen_laden
from app.main import app
from app.models import Basis


@pytest.fixture
def eingang(tmp_path: Path) -> Path:
    verzeichnis = tmp_path / "eingang"
    verzeichnis.mkdir()
    return verzeichnis


@pytest.fixture
def client(eingang: Path) -> Iterator[TestClient]:
    """API-Client gegen eine frische In-Memory-Datenbank je Test."""
    engine = engine_erstellen("sqlite://", poolclass=StaticPool)
    Basis.metadata.create_all(engine)
    fabrik = sessionmaker(bind=engine, expire_on_commit=False)

    def test_session() -> Iterator[Session]:
        with fabrik() as session:
            yield session

    app.dependency_overrides[session_bereitstellen] = test_session
    app.dependency_overrides[einstellungen_laden] = lambda: Einstellungen(
        datenbank_url="sqlite://", eingang_verzeichnis=eingang
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()
