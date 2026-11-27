from fastapi import APIRouter

from app.api.abhaengigkeiten import AnalyseServiceAbh
from app.api.parameter import FilterAbh
from app.schemas.analyse import KorrelationenAntwort

router = APIRouter(prefix="/korrelationen", tags=["Analyse"])


@router.get("", response_model=KorrelationenAntwort)
def korrelationen_berechnen(
    service: AnalyseServiceAbh, filter: FilterAbh, katalog_id: str | None = None
) -> KorrelationenAntwort:
    """Fester Katalog K1–K6, jeweils mit Fallzahl und Hinweis: Korrelation ist keine Kausalität."""
    return service.korrelationen(filter, katalog_id)
