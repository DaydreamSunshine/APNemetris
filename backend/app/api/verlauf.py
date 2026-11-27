from fastapi import APIRouter

from app.api.abhaengigkeiten import AnalyseServiceAbh
from app.api.parameter import BasisParameter, FilterAbh
from app.schemas.analyse import VerlaufAntwort
from app.services.analyse.datensatz import Basis
from app.services.analyse.kennzahlen import Intervall

router = APIRouter(prefix="/verlauf", tags=["Analyse"])


@router.get("", response_model=VerlaufAntwort)
def verlauf_lesen(
    service: AnalyseServiceAbh,
    filter: FilterAbh,
    basis: BasisParameter = Basis.GESAMT,
    intervall: Intervall = Intervall.WOCHE,
) -> VerlaufAntwort:
    """Kennzahlen je Tag/Woche; mit Schraubstelle zusätzlich Drehmoment/Winkel und Grenzwerte."""
    return service.verlauf(filter, basis, intervall)
