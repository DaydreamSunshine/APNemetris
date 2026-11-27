from fastapi import APIRouter

from app.api.abhaengigkeiten import AnalyseServiceAbh
from app.api.parameter import BasisParameter, FilterAbh
from app.schemas.analyse import KennzahlenAntwort
from app.services.analyse.datensatz import Basis

router = APIRouter(prefix="/kennzahlen", tags=["Analyse"])


@router.get("", response_model=KennzahlenAntwort)
def kennzahlen_lesen(
    service: AnalyseServiceAbh, filter: FilterAbh, basis: BasisParameter = Basis.GESAMT
) -> KennzahlenAntwort:
    """FTTQ, Nacharbeit, NOK, Überlauf mit Fallzahl, Zeitraum und Referenzwert; Modusverteilung."""
    return service.kennzahlen(filter, basis)
