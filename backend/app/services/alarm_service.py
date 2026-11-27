"""Schreibpfad der Analyse: Regelkatalog → gebündelte, deduplizierte, persistente Alarme.

Analysefenster sind die gelieferten Datenwellen (`ingestion_batch`) in zeitlicher
Reihenfolge. Vergleichsbasis einer Welle sind alle Daten davor (rollierende Referenz;
für Welle 1 ist das die historische August-Lieferung). Die erste Lieferung hat keine
Vergleichsbasis; für sie laufen nur die fensterinternen Regeln.

Deduplizierung über den Fingerabdruck (Regelwerk-Version, Fenster, Regel, Kennzahl,
Kontext, Richtung): Eine erneute Auswertung aktualisiert vorhandene Alarme, statt sie
doppelt anzulegen. Status und Erkennungszeitpunkt bleiben dabei erhalten.
"""

from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.models.alarm import Alarm, AlarmStatus, Schweregrad
from app.repositories.alarm_repository import AlarmRepository
from app.schemas.alarm import AlarmauswertungErgebnis
from app.services.analyse.auffaelligkeiten import Analysefenster, Treffer, regeln_ausfuehren
from app.services.analyse.datensatz import Analysezeile, Dimension
from app.services.analyse.regelwerk import REGELWERK_VERSION, runden_anteil, runden_wert
from app.services.analyse_service import AnalyseService
from app.services.fehler import NichtGefunden

# Nur diese Schweregrade werden als Alarm persistiert.
PERSISTIERTE_SCHWEREGRADE = frozenset(
    {Schweregrad.KRITISCH, Schweregrad.WARNUNG, Schweregrad.INFORMATION}
)


def analysefenster_bilden(zeilen: Sequence[Analysezeile]) -> list[Analysefenster]:
    """Ein Fenster je Datenwelle, chronologisch; Basis = alle Daten vor der Welle."""
    reihenfolge: list[str] = []
    je_batch: dict[str, list[Analysezeile]] = {}
    for z in zeilen:  # Zeilen sind chronologisch sortiert
        if z.roh.ingestion_batch not in je_batch:
            reihenfolge.append(z.roh.ingestion_batch)
        je_batch.setdefault(z.roh.ingestion_batch, []).append(z)

    fenster: list[Analysefenster] = []
    for i, batch in enumerate(reihenfolge):
        beginn = je_batch[batch][0].roh.produktionszeitpunkt
        basis = [z for z in zeilen if z.roh.produktionszeitpunkt < beginn]
        vorher = ", ".join(reihenfolge[:i])
        fenster.append(
            Analysefenster(
                id=batch,
                bezeichnung=f"Datenwelle {batch}",
                zeilen=je_batch[batch],
                basis=basis,
                basis_beschreibung=(
                    f"alle Daten vor Beginn der Welle: {vorher}" if vorher else "keine"
                ),
            )
        )
    return fenster


class AlarmService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = AlarmRepository(session)
        self._analyse = AnalyseService(session)

    def auswerten(self) -> AlarmauswertungErgebnis:
        _, zeilen = self._analyse.zeilen()
        stellen_je_station: dict[str, set[str]] = {}
        for z in zeilen:
            stellen_je_station.setdefault(z.roh.station, set()).add(z.roh.schraubstelle)
        prozessgruppen = self._repository.prozessgruppen_synchronisieren(stellen_je_station)
        ids = {
            Dimension.SCHRAUBSTELLE: self._repository.schraubstellen_ids(),
            Dimension.PROZESSGRUPPE: prozessgruppen,
            Dimension.PRODUKTVARIANTE: self._repository.varianten_ids(),
            Dimension.WERKSTUECKTRAEGER: self._repository.traeger_ids(),
        }

        fenster = analysefenster_bilden(zeilen)
        treffer: dict[str, Treffer] = {}
        for f in fenster:
            for tr in regeln_ausfuehren(f):
                if tr.schweregrad in PERSISTIERTE_SCHWEREGRADE:
                    treffer.setdefault(tr.fingerabdruck, tr)

        vorhanden = self._repository.nach_fingerabdruck()
        neu = aktualisiert = unveraendert = 0
        for fingerabdruck, tr in treffer.items():
            werte = self._werte(tr)
            alarm = vorhanden.get(fingerabdruck)
            if alarm is None:
                alarm = Alarm(
                    fingerabdruck=fingerabdruck,
                    status=AlarmStatus.OFFEN.value,
                    regel_id=tr.regel_id,
                    regelwerk_version=REGELWERK_VERSION,
                    fenster=tr.fenster_id,
                    kontext_typ=tr.kontext_typ.value,
                    **self._kontext_ids(tr, ids),
                    **werte,
                )
                self._repository.hinzufuegen(alarm)
                neu += 1
            elif any(getattr(alarm, feld) != wert for feld, wert in werte.items()):
                for feld, wert in werte.items():
                    setattr(alarm, feld, wert)
                aktualisiert += 1
            else:
                unveraendert += 1
        self._repository.speichern()
        return AlarmauswertungErgebnis(
            regelwerk_version=REGELWERK_VERSION,
            fenster=[f.id for f in fenster],
            anzahl_treffer=len(treffer),
            neu=neu,
            aktualisiert=aktualisiert,
            unveraendert=unveraendert,
        )

    @staticmethod
    def _werte(tr: Treffer) -> dict[str, object]:
        runden = runden_anteil if tr.einheit == "Anteil" else runden_wert
        return {
            "titel": tr.titel[:255],
            "schweregrad": tr.schweregrad.value,
            "beginn": tr.beginn,
            "ende": tr.ende,
            "kontext_bezeichnung": tr.kontext_bezeichnung,
            "kennzahl": tr.kennzahl,
            "einheit": tr.einheit,
            "aktueller_wert": runden(tr.aktueller_wert) or 0.0,
            "referenzwert": runden(tr.referenzwert),
            "fallzahl": tr.fallzahl,
            "referenz_fallzahl": tr.referenz_fallzahl,
            "pruefgroesse": runden_wert(tr.pruefgroesse),
            "beobachtung": tr.beobachtung,
            "interpretation": tr.interpretation,
            "moegliche_einflussfaktoren": tr.einflussfaktoren,
            "begruendung": tr.begruendung,
            "betroffene": ",".join(tr.betroffene) or None,
        }

    @staticmethod
    def _kontext_ids(tr: Treffer, ids: dict[Dimension, dict[str, int]]) -> dict[str, int | None]:
        spalten = {
            Dimension.SCHRAUBSTELLE: "schraubstelle_id",
            Dimension.PROZESSGRUPPE: "prozessgruppe_id",
            Dimension.PRODUKTVARIANTE: "produktvariante_id",
            Dimension.WERKSTUECKTRAEGER: "werkstuecktraeger_id",
        }
        spalte = spalten.get(tr.kontext_typ)
        if spalte is None:
            return {}
        return {spalte: ids[tr.kontext_typ].get(tr.kontext_kennung)}

    def auflisten(
        self,
        *,
        schweregrad: Schweregrad | None = None,
        status: AlarmStatus | None = None,
        regel_id: str | None = None,
        kontext_typ: Dimension | None = None,
        fenster: str | None = None,
    ) -> Sequence[Alarm]:
        alarme = self._repository.auflisten(
            schweregrad=schweregrad.value if schweregrad else None,
            status=status.value if status else None,
            regel_id=regel_id,
            kontext_typ=kontext_typ.value if kontext_typ else None,
            fenster=fenster,
        )
        rang = {"Kritisch": 0, "Warnung": 1, "Information": 2, "Unbekannt": 3, "Normal": 4}
        # Wichtigste zuerst, innerhalb gleichen Schweregrads die neueste Welle zuerst.
        return sorted(alarme, key=lambda a: (rang[a.schweregrad], -a.beginn.timestamp(), a.id))

    def lesen(self, alarm_id: int) -> Alarm:
        alarm = self._repository.lesen(alarm_id)
        if alarm is None:
            raise NichtGefunden(f"Alarm {alarm_id} existiert nicht.")
        return alarm

    def status_setzen(self, alarm_id: int, status: AlarmStatus) -> Alarm:
        alarm = self.lesen(alarm_id)
        alarm.status = status.value
        self._repository.speichern()
        return alarm
