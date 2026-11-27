from collections.abc import Sequence

from fastapi import APIRouter

from app.api.abhaengigkeiten import ImportlaufServiceAbh
from app.models.importlauf import Importlauf
from app.schemas.importlauf import EingangErgebnis, ImportlaufLesen
from app.services.importlauf_service import EingangDurchlauf

router = APIRouter(prefix="/importlaeufe", tags=["Importläufe"])


@router.get("", response_model=list[ImportlaufLesen])
def importlaeufe_auflisten(service: ImportlaufServiceAbh) -> Sequence[Importlauf]:
    return service.auflisten()


@router.post("/eingang-verarbeiten", response_model=EingangErgebnis)
def eingang_verarbeiten(service: ImportlaufServiceAbh) -> EingangDurchlauf:
    """Übernimmt alle noch unbekannten Dateien aus dem Eingangsverzeichnis."""
    return service.eingang_verarbeiten()
