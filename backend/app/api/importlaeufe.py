from collections.abc import Sequence

from fastapi import APIRouter, UploadFile

from app.api.abhaengigkeiten import EinstellungenAbh, ImportlaufServiceAbh
from app.models.importlauf import Importlauf
from app.schemas.importlauf import EingangErgebnis, ImportlaufLesen, UploadErgebnis
from app.services.fehler import DateiZuGross
from app.services.importlauf_service import EingangDurchlauf

router = APIRouter(prefix="/importlaeufe", tags=["Importläufe"])


@router.get("", response_model=list[ImportlaufLesen])
def importlaeufe_auflisten(service: ImportlaufServiceAbh) -> Sequence[Importlauf]:
    return service.auflisten()


@router.post("/hochladen", response_model=UploadErgebnis)
async def csv_hochladen(
    service: ImportlaufServiceAbh,
    einstellungen: EinstellungenAbh,
    datei: UploadFile,
) -> UploadErgebnis:
    """Prüft eine hochgeladene CSV-Datei (Endung, BOM, Spaltenanzahl) und legt sie ab."""
    if datei.size is not None and datei.size > einstellungen.max_upload_bytes:
        grenze_mb = einstellungen.max_upload_bytes // (1024 * 1024)
        raise DateiZuGross(f"Die Datei ist zu groß (Grenze: {grenze_mb} MB).")
    inhalt = await datei.read()
    dateiname = service.datei_hochladen(datei.filename or "", inhalt)
    return UploadErgebnis(dateiname=dateiname)


@router.post("/eingang-verarbeiten", response_model=EingangErgebnis)
def eingang_verarbeiten(service: ImportlaufServiceAbh) -> EingangDurchlauf:
    """Übernimmt alle noch unbekannten Dateien aus dem Eingangsverzeichnis."""
    return service.eingang_verarbeiten()
