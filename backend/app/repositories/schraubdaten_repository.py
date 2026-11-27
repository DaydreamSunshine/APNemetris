"""DB-Zugriff für den Import der Schraubdaten."""

from collections.abc import Iterable, Sequence
from typing import Any

from sqlalchemy import insert, inspect, select
from sqlalchemy.orm import Session

from app.models.importlauf import ImportFehler, Importlauf, SchraubdatenRohzeile
from app.models.produktion import Produkt, Schraubfall, Schraubvorgang
from app.models.stammdaten import (
    Produktvariante,
    Schraubstelle,
    SchraubstellenKonfiguration,
    Station,
    Werkstuecktraeger,
)

# SQLite erlaubt nur begrenzt viele Parameter je Abfrage.
IN_BLOCKGROESSE = 500

BENOETIGTE_TABELLEN = (
    Importlauf.__tablename__,
    ImportFehler.__tablename__,
    SchraubdatenRohzeile.__tablename__,
    Station.__tablename__,
    Schraubstelle.__tablename__,
    SchraubstellenKonfiguration.__tablename__,
    Produktvariante.__tablename__,
    Werkstuecktraeger.__tablename__,
    Produkt.__tablename__,
    Schraubfall.__tablename__,
    Schraubvorgang.__tablename__,
)

VorgangsSchluessel = tuple[str, str]  # (schraubfall_schluessel, status)


def _bloecke(werte: Sequence[str]) -> Iterable[Sequence[str]]:
    for start in range(0, len(werte), IN_BLOCKGROESSE):
        yield werte[start : start + IN_BLOCKGROESSE]


class SchraubdatenRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def fehlende_tabellen(self) -> list[str]:
        vorhanden = set(inspect(self._session.connection()).get_table_names())
        return [name for name in BENOETIGTE_TABELLEN if name not in vorhanden]

    def importlauf_zur_pruefsumme(self, pruefsumme: str) -> Importlauf | None:
        abfrage = select(Importlauf).where(Importlauf.pruefsumme == pruefsumme)
        return self._session.scalars(abfrage).one_or_none()

    def stationen(self) -> dict[str, Station]:
        return {s.stationsnummer: s for s in self._session.scalars(select(Station))}

    def schraubstellen(self) -> dict[str, Schraubstelle]:
        return {s.schraubstellen_kennung: s for s in self._session.scalars(select(Schraubstelle))}

    def konfigurationen(self) -> list[SchraubstellenKonfiguration]:
        return list(self._session.scalars(select(SchraubstellenKonfiguration)))

    def produktvarianten(self) -> dict[str, Produktvariante]:
        return {v.variantenkennung: v for v in self._session.scalars(select(Produktvariante))}

    def werkstuecktraeger(self) -> dict[str, Werkstuecktraeger]:
        return {t.traegerkennung: t for t in self._session.scalars(select(Werkstuecktraeger))}

    def produkte(self, kennungen: Sequence[str]) -> dict[str, Produkt]:
        ergebnis: dict[str, Produkt] = {}
        for block in _bloecke(kennungen):
            abfrage = select(Produkt).where(Produkt.produkt_kennung.in_(block))
            ergebnis.update({p.produkt_kennung: p for p in self._session.scalars(abfrage)})
        return ergebnis

    def schraubfaelle(self, schluessel: Sequence[str]) -> dict[str, Schraubfall]:
        ergebnis: dict[str, Schraubfall] = {}
        for block in _bloecke(schluessel):
            abfrage = select(Schraubfall).where(Schraubfall.schraubfall_schluessel.in_(block))
            ergebnis.update({f.schraubfall_schluessel: f for f in self._session.scalars(abfrage)})
        return ergebnis

    def vorhandene_vorgaenge(self, schluessel: Sequence[str]) -> dict[VorgangsSchluessel, int]:
        ergebnis: dict[VorgangsSchluessel, int] = {}
        for block in _bloecke(schluessel):
            abfrage = select(
                Schraubvorgang.schraubfall_schluessel, Schraubvorgang.status, Schraubvorgang.id
            ).where(Schraubvorgang.schraubfall_schluessel.in_(block))
            ergebnis.update({(s, st): i for s, st, i in self._session.execute(abfrage)})
        return ergebnis

    def hinzufuegen(self, objekt: object) -> None:
        self._session.add(objekt)

    def zwischenspeichern(self) -> None:
        self._session.flush()

    def schraubvorgaenge_einfuegen(
        self, zeilen: list[dict[str, Any]]
    ) -> dict[VorgangsSchluessel, int]:
        if not zeilen:
            return {}
        abfrage = insert(Schraubvorgang).returning(
            Schraubvorgang.schraubfall_schluessel, Schraubvorgang.status, Schraubvorgang.id
        )
        ergebnis = self._session.execute(abfrage, zeilen)
        return {(s, st): i for s, st, i in ergebnis}

    def rohzeilen_einfuegen(self, zeilen: list[dict[str, Any]]) -> None:
        if zeilen:
            self._session.execute(insert(SchraubdatenRohzeile), zeilen)
