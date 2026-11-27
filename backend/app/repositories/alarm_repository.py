"""DB-Zugriff für persistente Alarme und die abgeleiteten Prozessgruppen."""

from collections.abc import Mapping, Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.alarm import Alarm
from app.models.stammdaten import (
    Produktvariante,
    Prozessgruppe,
    ProzessgruppenZuordnung,
    Schraubstelle,
    Werkstuecktraeger,
)

PROZESSGRUPPE_TYP_STATION = "station"


def prozessgruppen_name(station: str) -> str:
    return f"Station {station}"


class AlarmRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def auflisten(
        self,
        *,
        schweregrad: str | None = None,
        status: str | None = None,
        regel_id: str | None = None,
        kontext_typ: str | None = None,
        fenster: str | None = None,
    ) -> Sequence[Alarm]:
        abfrage = select(Alarm)
        if schweregrad:
            abfrage = abfrage.where(Alarm.schweregrad == schweregrad)
        if status:
            abfrage = abfrage.where(Alarm.status == status)
        if regel_id:
            abfrage = abfrage.where(Alarm.regel_id == regel_id)
        if kontext_typ:
            abfrage = abfrage.where(Alarm.kontext_typ == kontext_typ)
        if fenster:
            abfrage = abfrage.where(Alarm.fenster == fenster)
        return self._session.scalars(abfrage.order_by(Alarm.id)).all()

    def lesen(self, alarm_id: int) -> Alarm | None:
        return self._session.get(Alarm, alarm_id)

    def nach_fingerabdruck(self) -> dict[str, Alarm]:
        return {a.fingerabdruck: a for a in self._session.scalars(select(Alarm))}

    def hinzufuegen(self, alarm: Alarm) -> None:
        self._session.add(alarm)

    def speichern(self) -> None:
        self._session.commit()

    def schraubstellen_ids(self) -> dict[str, int]:
        abfrage = select(Schraubstelle.schraubstellen_kennung, Schraubstelle.id)
        return {kennung: id_ for kennung, id_ in self._session.execute(abfrage)}

    def varianten_ids(self) -> dict[str, int]:
        abfrage = select(Produktvariante.variantenkennung, Produktvariante.id)
        return {kennung: id_ for kennung, id_ in self._session.execute(abfrage)}

    def traeger_ids(self) -> dict[str, int]:
        abfrage = select(Werkstuecktraeger.traegerkennung, Werkstuecktraeger.id)
        return {kennung: id_ for kennung, id_ in self._session.execute(abfrage)}

    def prozessgruppen_synchronisieren(
        self, stellen_je_station: Mapping[str, set[str]]
    ) -> dict[str, int]:
        """Legt je logischer Station eine Prozessgruppe an und hält die Zuordnung aktuell.

        Liefert Stationsnummer → ID der Prozessgruppe.
        """
        stellen_ids = self.schraubstellen_ids()
        vorhanden = {
            g.name: g
            for g in self._session.scalars(
                select(Prozessgruppe).where(Prozessgruppe.typ == PROZESSGRUPPE_TYP_STATION)
            )
        }
        ergebnis: dict[str, int] = {}
        for station in sorted(stellen_je_station):
            name = prozessgruppen_name(station)
            gruppe = vorhanden.get(name)
            if gruppe is None:
                gruppe = Prozessgruppe(name=name, typ=PROZESSGRUPPE_TYP_STATION)
                self._session.add(gruppe)
                self._session.flush()
            self._session.execute(
                delete(ProzessgruppenZuordnung).where(
                    ProzessgruppenZuordnung.prozessgruppe_id == gruppe.id
                )
            )
            for kennung in sorted(stellen_je_station[station]):
                self._session.add(
                    ProzessgruppenZuordnung(
                        prozessgruppe_id=gruppe.id, schraubstelle_id=stellen_ids[kennung]
                    )
                )
            ergebnis[station] = gruppe.id
        self._session.flush()
        return ergebnis
