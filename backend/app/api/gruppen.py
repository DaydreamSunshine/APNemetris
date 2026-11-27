"""Gruppenvergleiche: Schraubstellen, Prozessgruppen, Varianten, Werkstückträger."""

from fastapi import APIRouter

from app.api.abhaengigkeiten import AnalyseServiceAbh
from app.api.parameter import BasisParameter, FilterAbh
from app.schemas.analyse import GruppenAntwort
from app.services.analyse.datensatz import Basis, Dimension

router = APIRouter(tags=["Gruppenvergleich"])


@router.get("/schraubstellen", response_model=GruppenAntwort)
def schraubstellen_vergleichen(
    service: AnalyseServiceAbh, filter: FilterAbh, basis: BasisParameter = Basis.GESAMT
) -> GruppenAntwort:
    return service.gruppen(filter, basis, Dimension.SCHRAUBSTELLE)


@router.get("/prozessgruppen", response_model=GruppenAntwort)
def prozessgruppen_vergleichen(
    service: AnalyseServiceAbh, filter: FilterAbh, basis: BasisParameter = Basis.GESAMT
) -> GruppenAntwort:
    return service.gruppen(filter, basis, Dimension.PROZESSGRUPPE)


@router.get("/varianten", response_model=GruppenAntwort)
def varianten_vergleichen(
    service: AnalyseServiceAbh, filter: FilterAbh, basis: BasisParameter = Basis.GESAMT
) -> GruppenAntwort:
    return service.gruppen(filter, basis, Dimension.PRODUKTVARIANTE)


@router.get("/werkstuecktraeger", response_model=GruppenAntwort)
def werkstuecktraeger_vergleichen(
    service: AnalyseServiceAbh, filter: FilterAbh, basis: BasisParameter = Basis.GESAMT
) -> GruppenAntwort:
    return service.gruppen(filter, basis, Dimension.WERKSTUECKTRAEGER)
