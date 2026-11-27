from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.api.abhaengigkeiten import AnalyseServiceAbh
from app.api.parameter import FilterAbh
from app.schemas.analyse import SchraubfaelleAntwort
from app.services.analyse.regelwerk import Qualitaetsklasse

router = APIRouter(prefix="/schraubfaelle", tags=["Analyse"])

Sortierung = Literal["zeitpunkt_ab", "zeitpunkt_auf", "drehmoment_abweichung", "winkel_ab"]


@router.get("", response_model=SchraubfaelleAntwort)
def schraubfaelle_auflisten(
    service: AnalyseServiceAbh,
    filter: FilterAbh,
    klasse: Qualitaetsklasse | None = None,
    nur_auffaellige: bool = False,
    seite: Annotated[int, Query(ge=1)] = 1,
    seitengroesse: Annotated[int, Query(ge=1, le=500)] = 50,
    sortierung: Sortierung = "zeitpunkt_ab",
) -> SchraubfaelleAntwort:
    """Drilldown auf einzelne Erstversuche mit Klasse, Messwerten und Grenzwerten."""
    return service.schraubfaelle(filter, klasse, nur_auffaellige, seite, seitengroesse, sortierung)
