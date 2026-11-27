"""Lesender DB-Zugriff für die Analyse (Erstversuche, Datenstand, Konfigurationen)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from app.models.importlauf import Importlauf
from app.models.produktion import Produkt, Schraubfall, Schraubvorgang
from app.models.stammdaten import (
    Produktvariante,
    Schraubstelle,
    SchraubstellenKonfiguration,
    Station,
    Werkstuecktraeger,
)
from app.services.analyse.merkmale import Rohvorgang

STATUS_ERSTVERSUCH = "10"
STATUS_ENDERGEBNIS = "00"


@dataclass(frozen=True)
class Batchstand:
    ingestion_batch: str
    anzahl_vorgaenge: int
    anzahl_produkte: int
    erster_zeitpunkt: datetime
    letzter_zeitpunkt: datetime
    anzahl_produktionstage: int


@dataclass(frozen=True)
class Konfigurationsstand:
    id: int
    schraubstelle: str
    station: str
    station_sps: str
    positionsnummer: int
    beschreibung: str
    drehmoment_min: float
    drehmoment_max: float
    winkel_min: float
    winkel_max: float
    erstmals_gesehen: datetime
    zuletzt_gesehen: datetime
    anzahl_vorgaenge: int


class AnalyseRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def datenstand_version(self) -> str:
        """Kennung des Datenstands; ändert sich mit jedem Import neuer Vorgänge."""
        anzahl, max_id = self._session.execute(
            select(func.count(Schraubvorgang.id), func.max(Schraubvorgang.id))
        ).one()
        max_lauf = self._session.scalar(select(func.max(Importlauf.id)))
        return f"{anzahl or 0}-{max_id or 0}-{max_lauf or 0}"

    def erstversuche(self) -> list[Rohvorgang]:
        """Alle Erstversuche (Status 10) mit Kontext, Grenzwerten und Endergebnis-Status."""
        v = aliased(Schraubvorgang)
        e = aliased(Schraubvorgang)
        k = aliased(SchraubstellenKonfiguration)
        abfrage = (
            select(
                Schraubfall.id,
                Produkt.id,
                Produkt.produkt_kennung,
                Produkt.produktionszeitpunkt,
                v.ingestion_batch,
                Produktvariante.variantenkennung,
                Werkstuecktraeger.traegerkennung,
                Schraubstelle.schraubstellen_kennung,
                Station.stationsnummer,
                k.station_sps,
                k.id,
                k.beschreibung,
                v.sequenznummer,
                v.sps_status,
                v.versuchsanzahl,
                v.drehmoment_ist_nm,
                v.drehmoment_status,
                v.winkel_ist_grad,
                v.winkel_status,
                k.drehmoment_min_nm,
                k.drehmoment_max_nm,
                k.winkel_min_grad,
                k.winkel_max_grad,
                e.sps_status,
            )
            .select_from(v)
            .join(Schraubfall, Schraubfall.id == v.schraubfall_id)
            .join(Produkt, Produkt.id == Schraubfall.produkt_id)
            .join(Produktvariante, Produktvariante.id == Produkt.produktvariante_id)
            .join(Werkstuecktraeger, Werkstuecktraeger.id == Produkt.werkstuecktraeger_id)
            .join(Schraubstelle, Schraubstelle.id == Schraubfall.schraubstelle_id)
            .join(k, k.id == v.konfiguration_id)
            .join(Station, Station.id == k.station_id)
            .outerjoin(e, (e.schraubfall_id == Schraubfall.id) & (e.status == STATUS_ENDERGEBNIS))
            .where(v.status == STATUS_ERSTVERSUCH)
            .order_by(Produkt.produktionszeitpunkt, Schraubfall.id)
        )
        return [Rohvorgang(*zeile) for zeile in self._session.execute(abfrage)]

    def batchstaende(self) -> list[Batchstand]:
        tag = func.date(Produkt.produktionszeitpunkt)
        abfrage = (
            select(
                Schraubvorgang.ingestion_batch,
                func.count(Schraubvorgang.id),
                func.count(func.distinct(Produkt.id)),
                func.min(Produkt.produktionszeitpunkt),
                func.max(Produkt.produktionszeitpunkt),
                func.count(func.distinct(tag)),
            )
            .join(Schraubfall, Schraubfall.id == Schraubvorgang.schraubfall_id)
            .join(Produkt, Produkt.id == Schraubfall.produkt_id)
            .group_by(Schraubvorgang.ingestion_batch)
            .order_by(func.min(Produkt.produktionszeitpunkt))
        )
        return [Batchstand(*zeile) for zeile in self._session.execute(abfrage)]

    def konfigurationen(self) -> list[Konfigurationsstand]:
        anzahl = (
            select(Schraubvorgang.konfiguration_id, func.count(Schraubvorgang.id).label("n"))
            .group_by(Schraubvorgang.konfiguration_id)
            .subquery()
        )
        k = SchraubstellenKonfiguration
        abfrage = (
            select(
                k.id,
                Schraubstelle.schraubstellen_kennung,
                Station.stationsnummer,
                k.station_sps,
                k.positionsnummer,
                k.beschreibung,
                k.drehmoment_min_nm,
                k.drehmoment_max_nm,
                k.winkel_min_grad,
                k.winkel_max_grad,
                k.erstmals_gesehen,
                k.zuletzt_gesehen,
                func.coalesce(anzahl.c.n, 0),
            )
            .join(Schraubstelle, Schraubstelle.id == k.schraubstelle_id)
            .join(Station, Station.id == k.station_id)
            .outerjoin(anzahl, anzahl.c.konfiguration_id == k.id)
            .order_by(k.erstmals_gesehen, k.id)
        )
        return [Konfigurationsstand(*zeile) for zeile in self._session.execute(abfrage)]

    def importlaeufe(self) -> Sequence[Importlauf]:
        abfrage = select(Importlauf).order_by(Importlauf.importiert_am, Importlauf.id)
        return self._session.scalars(abfrage).all()
