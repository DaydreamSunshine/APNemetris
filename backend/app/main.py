from fastapi import FastAPI
from fastapi.routing import APIRoute

from app import __version__
from app.api import api_router


def operation_id_erzeugen(route: APIRoute) -> str:
    # Funktionsname als operationId: ergibt lesbare Namen in den generierten API-Typen.
    return route.name


app = FastAPI(
    title="Schraubprozessdaten-Analyse",
    version=__version__,
    generate_unique_id_function=operation_id_erzeugen,
)
app.include_router(api_router)
