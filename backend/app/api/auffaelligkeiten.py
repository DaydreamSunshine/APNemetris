from fastapi import APIRouter

from app.api.abhaengigkeiten import AnalyseServiceAbh
from app.api.parameter import BasisParameter, FilterAbh
from app.models.alarm import Schweregrad
from app.schemas.analyse import Auffaelligkeit, AuffaelligkeitenAntwort
from app.services.analyse.datensatz import Basis

router = APIRouter(prefix="/auffaelligkeiten", tags=["Analyse"])


@router.get("", response_model=AuffaelligkeitenAntwort)
def auffaelligkeiten_ermitteln(
    service: AnalyseServiceAbh,
    filter: FilterAbh,
    basis: BasisParameter = Basis.GESAMT,
    schweregrad: Schweregrad | None = None,
    regel_id: str | None = None,
) -> AuffaelligkeitenAntwort:
    """Regelkatalog on-the-fly über das Fenster; nichts wird gespeichert."""
    return service.auffaelligkeiten(filter, basis, schweregrad, regel_id)


@router.get("/{auffaelligkeit_id}", response_model=Auffaelligkeit)
def auffaelligkeit_lesen(
    auffaelligkeit_id: str,
    service: AnalyseServiceAbh,
    filter: FilterAbh,
    basis: BasisParameter = Basis.GESAMT,
) -> Auffaelligkeit:
    """Einzelne Auffälligkeit; gilt für denselben Filter und dieselbe Vergleichsbasis."""
    return service.auffaelligkeit(auffaelligkeit_id, filter, basis)
