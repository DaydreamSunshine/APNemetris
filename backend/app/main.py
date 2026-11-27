import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app import __version__
from app.api import api_router
from app.services.fehler import DateiZuGross, NichtGefunden, UngueltigeDatei
from app.services.schraubdaten_import_service import DatenbankNichtMigriert

logger = logging.getLogger(__name__)


def operation_id_erzeugen(route: APIRoute) -> str:
    # Funktionsname als operationId: ergibt lesbare Namen in den generierten API-Typen.
    return route.name


app = FastAPI(
    title="Schraubprozessdaten-Analyse",
    version=__version__,
    description=(
        "Deterministische, request-getriebene Auswertung von Schraubprozessdaten "
        "(siehe docs/Analysekonzept.md). Jede Kennzahl liefert Wert, Fallzahl, Zeitraum "
        "und Referenzwert; jede Antwort trägt die Regelwerk-Version."
    ),
    generate_unique_id_function=operation_id_erzeugen,
)
app.include_router(api_router)


@app.exception_handler(NichtGefunden)
def nicht_gefunden(_: Request, fehler: NichtGefunden) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(fehler)})


@app.exception_handler(UngueltigeDatei)
def ungueltige_datei(_: Request, fehler: UngueltigeDatei) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(fehler)})


@app.exception_handler(DateiZuGross)
def datei_zu_gross(_: Request, fehler: DateiZuGross) -> JSONResponse:
    return JSONResponse(status_code=413, content={"detail": str(fehler)})


@app.exception_handler(DatenbankNichtMigriert)
def nicht_migriert(_: Request, fehler: DatenbankNichtMigriert) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(fehler)})


@app.exception_handler(Exception)
def unerwarteter_fehler(_: Request, fehler: Exception) -> JSONResponse:
    # Keine Stacktraces an die Oberfläche; Details nur im Server-Log.
    logger.exception("Unerwarteter Fehler", exc_info=fehler)
    return JSONResponse(
        status_code=500,
        content={"detail": "Interner Fehler bei der Auswertung. Bitte erneut versuchen."},
    )
