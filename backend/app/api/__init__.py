from fastapi import APIRouter

from app.api import (
    alarme,
    auffaelligkeiten,
    datenstand,
    gruppen,
    importlaeufe,
    kennzahlen,
    korrelationen,
    schraubfaelle,
    system,
    verlauf,
)

api_router = APIRouter(prefix="/api")
for modul in (
    system,
    importlaeufe,
    datenstand,
    kennzahlen,
    verlauf,
    gruppen,
    auffaelligkeiten,
    korrelationen,
    schraubfaelle,
    alarme,
):
    api_router.include_router(modul.router)
