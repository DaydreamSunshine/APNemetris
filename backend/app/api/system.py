from fastapi import APIRouter

from app import __version__
from app.api.abhaengigkeiten import SessionAbh
from app.datenbank import datenbank_erreichbar
from app.schemas.system import StatusAntwort

router = APIRouter(tags=["System"])


@router.get("/status", response_model=StatusAntwort)
def status_lesen(session: SessionAbh) -> StatusAntwort:
    return StatusAntwort(
        status="ok",
        datenbank_erreichbar=datenbank_erreichbar(session),
        version=__version__,
    )
