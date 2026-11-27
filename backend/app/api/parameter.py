"""Gemeinsame Query-Parameter der Analyse-Endpunkte."""

from datetime import date
from typing import Annotated

from fastapi import Depends, Query

from app.services.analyse.datensatz import Basis, Datenfilter


def datenfilter(
    von: Annotated[date | None, Query(description="Erster Produktionstag (einschließlich)")] = None,
    bis: Annotated[
        date | None, Query(description="Letzter Produktionstag (einschließlich)")
    ] = None,
    batch: Annotated[str | None, Query(description="Datenwelle (ingestion_batch)")] = None,
    schraubstelle: Annotated[str | None, Query(description="z. B. A-FS-8")] = None,
    prozessgruppe: Annotated[str | None, Query(description="Logische Station, z. B. 50")] = None,
    produktvariante: Annotated[str | None, Query()] = None,
    werkstuecktraeger: Annotated[str | None, Query()] = None,
) -> Datenfilter:
    return Datenfilter(
        von=von,
        bis=bis,
        batch=batch or None,
        schraubstelle=schraubstelle or None,
        prozessgruppe=prozessgruppe or None,
        produktvariante=produktvariante or None,
        werkstuecktraeger=werkstuecktraeger or None,
    )


FilterAbh = Annotated[Datenfilter, Depends(datenfilter)]
BasisParameter = Annotated[
    Basis,
    Query(
        description=(
            "Vergleichsbasis des Referenzwerts: gesamt (Standard), rest (Komplement des "
            "Fensters), vorher (alle Daten davor), historisch (August-Lieferung) sowie die "
            "jeweils beste oder schlechteste Woche des gesamten Bestands nach NOK-Rate oder "
            "FTTQ (beste_nok, schlechteste_nok, beste_fttq, schlechteste_fttq)"
        )
    ),
]
