from fastapi import APIRouter

from app.api.abhaengigkeiten import AnalyseServiceAbh
from app.schemas.analyse import Auswahlwerte, DatenstandAntwort, RegelwerkAntwort

router = APIRouter(tags=["Datenstand"])


@router.get("/datenstand", response_model=DatenstandAntwort)
def datenstand_lesen(service: AnalyseServiceAbh) -> DatenstandAntwort:
    """Datenwellen über die Zeit, Importläufe und Konfigurationsversionen."""
    return service.datenstand()


@router.get("/auswahlwerte", response_model=Auswahlwerte)
def auswahlwerte_lesen(service: AnalyseServiceAbh) -> Auswahlwerte:
    """Werte für Filterlisten, aus den vorhandenen Daten."""
    return service.auswahlwerte()


@router.get("/regelwerk", response_model=RegelwerkAntwort)
def regelwerk_lesen(service: AnalyseServiceAbh) -> RegelwerkAntwort:
    """Methodik, Parameter und Regelkatalog mit Version (Transparenz)."""
    return service.regelwerk()
