import hashlib

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.datenbank import engine_erstellen
from app.models import Basis
from app.models.importlauf import Importlauf, ImportStatus
from app.services.schraubdaten_import_service import SchraubdatenImportService

KOPFZEILE = (
    "production_timestamp;ingestion_batch;product_id;product_variant;fixture_carrier;"
    "screw_point_id;position_number;sequence_number;station;station_plc;description;"
    "status;plc_status;attempt_count;torque_min_nm;torque_max_nm;torque_actual_nm;"
    "torque_status;angle_min_deg;angle_max_deg;angle_actual_deg;angle_status"
)
DATENZEILE = (
    "2026-09-01T08:00:00;wave_2026_09;P-1;VARIANT-A;CARRIER-1;A-FS-1;1;1;60;070;"
    "Verschraubung;10;I;1;20,0;25,0;22,5;00;5,0;10,0;7,5;00"
)
INHALT = f"{KOPFZEILE}\n{DATENZEILE}\n".encode()


def _session() -> Session:
    engine = engine_erstellen("sqlite://", poolclass=StaticPool)
    Basis.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)()


def _anzahl_laeufe(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Importlauf)) or 0


def test_registrierter_platzhalter_wird_importiert() -> None:
    session = _session()
    session.add(
        Importlauf(
            dateiname="alt.csv",
            pruefsumme=hashlib.sha256(INHALT).hexdigest(),
            anzahl_zeilen=0,
            status=ImportStatus.REGISTRIERT.value,
        )
    )
    session.commit()

    ergebnis = SchraubdatenImportService(session).datei_importieren("neu.csv", INHALT)

    assert ergebnis.bereits_importiert is False
    assert ergebnis.importlauf.status == ImportStatus.IMPORTIERT.value
    assert ergebnis.importlauf.anzahl_neu == 1
    assert _anzahl_laeufe(session) == 1


def test_identischer_inhalt_wird_nicht_erneut_verarbeitet() -> None:
    session = _session()
    service = SchraubdatenImportService(session)
    service.datei_importieren("erste.csv", INHALT)

    ergebnis = service.datei_importieren("kopie.csv", INHALT)

    assert ergebnis.bereits_importiert is True
    assert _anzahl_laeufe(session) == 1
