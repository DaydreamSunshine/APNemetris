"""Verdrahtung: baut Services für die Router zusammen."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.datenbank import session_bereitstellen
from app.konfiguration import Einstellungen, einstellungen_laden
from app.services.alarm_service import AlarmService
from app.services.analyse_service import AnalyseService
from app.services.importlauf_service import ImportlaufService

SessionAbh = Annotated[Session, Depends(session_bereitstellen)]
EinstellungenAbh = Annotated[Einstellungen, Depends(einstellungen_laden)]


def importlauf_service(session: SessionAbh, einstellungen: EinstellungenAbh) -> ImportlaufService:
    return ImportlaufService(session, einstellungen.eingang_verzeichnis)


ImportlaufServiceAbh = Annotated[ImportlaufService, Depends(importlauf_service)]


def analyse_service(session: SessionAbh) -> AnalyseService:
    return AnalyseService(session)


def alarm_service(session: SessionAbh) -> AlarmService:
    return AlarmService(session)


AnalyseServiceAbh = Annotated[AnalyseService, Depends(analyse_service)]
AlarmServiceAbh = Annotated[AlarmService, Depends(alarm_service)]
