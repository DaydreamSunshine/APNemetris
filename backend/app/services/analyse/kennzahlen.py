"""Stufe 3: Zählungen, Anteilskennzahlen, Verteilungen und Zeitfenster (rein).

Basis aller Anteile sind die Erstversuche (Status 10) = Schraubfälle.
Verteilungen schließen Überlaufcodes aus und weisen deren Anzahl getrennt aus.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum

from app.services.analyse import statistik
from app.services.analyse.datensatz import Analysezeile
from app.services.analyse.regelwerk import KLASSEN, Qualitaetsklasse


class Kennzahl(StrEnum):
    FTTQ = "fttq"
    NACHARBEITSQUOTE = "nacharbeitsquote"
    NOK_RATE = "nok_rate"
    UEBERLAUFQUOTE = "ueberlaufquote"


@dataclass(frozen=True)
class Kennzahlinfo:
    bezeichnung: str
    definition: str
    hoeher_ist_schlechter: bool


KENNZAHLEN: dict[Kennzahl, Kennzahlinfo] = {
    Kennzahl.FTTQ: Kennzahlinfo(
        "FTTQ", "Anteil Erstversuche mit Versuchsanzahl 1", hoeher_ist_schlechter=False
    ),
    Kennzahl.NACHARBEITSQUOTE: Kennzahlinfo(
        "Nacharbeitsquote", "Anteil Erstversuche mit Versuchsanzahl > 1", hoeher_ist_schlechter=True
    ),
    Kennzahl.NOK_RATE: Kennzahlinfo(
        "NOK-Rate", "Anteil Erstversuche mit SPS-Status N", hoeher_ist_schlechter=True
    ),
    Kennzahl.UEBERLAUFQUOTE: Kennzahlinfo(
        "Überlaufquote",
        "Anteil Erstversuche mit Überlaufcode (999,99 / 99,99 / 0,0)",
        hoeher_ist_schlechter=True,
    ),
}


@dataclass(frozen=True)
class Zaehlung:
    fallzahl: int = 0
    fttq: int = 0
    nacharbeit: int = 0
    nok: int = 0
    ueberlauf: int = 0
    endergebnis_nok: int = 0

    def zaehler(self, kennzahl: Kennzahl) -> int:
        return {
            Kennzahl.FTTQ: self.fttq,
            Kennzahl.NACHARBEITSQUOTE: self.nacharbeit,
            Kennzahl.NOK_RATE: self.nok,
            Kennzahl.UEBERLAUFQUOTE: self.ueberlauf,
        }[kennzahl]

    def anteil(self, kennzahl: Kennzahl) -> float | None:
        return self.zaehler(kennzahl) / self.fallzahl if self.fallzahl else None


def zaehlen(zeilen: Iterable[Analysezeile]) -> Zaehlung:
    n = fttq = nacharbeit = nok = ueberlauf = end_nok = 0
    for z in zeilen:
        m = z.merkmale
        n += 1
        fttq += m.ist_fttq
        nacharbeit += m.ist_nacharbeit
        nok += m.ist_nok
        ueberlauf += m.ist_ueberlauf
        end_nok += bool(m.endergebnis_nok)
    return Zaehlung(n, fttq, nacharbeit, nok, ueberlauf, end_nok)


def modusverteilung(zeilen: Iterable[Analysezeile]) -> dict[Qualitaetsklasse, int]:
    anzahl = {k.klasse: 0 for k in KLASSEN}
    for z in zeilen:
        anzahl[z.klasse] += 1
    return anzahl


@dataclass(frozen=True)
class Verteilung:
    anzahl: int
    anzahl_ausgeschlossen: int
    mittelwert: float | None
    standardabweichung: float | None
    minimum: float | None
    p25: float | None
    median: float | None
    p75: float | None
    maximum: float | None


def verteilung(werte: Sequence[float], anzahl_ausgeschlossen: int = 0) -> Verteilung:
    sortiert = sorted(werte)
    return Verteilung(
        anzahl=len(sortiert),
        anzahl_ausgeschlossen=anzahl_ausgeschlossen,
        mittelwert=statistik.mittelwert(sortiert),
        standardabweichung=statistik.standardabweichung(sortiert),
        minimum=sortiert[0] if sortiert else None,
        p25=statistik.quantil(sortiert, 0.25),
        median=statistik.quantil(sortiert, 0.5),
        p75=statistik.quantil(sortiert, 0.75),
        maximum=sortiert[-1] if sortiert else None,
    )


def drehmomentwerte(zeilen: Iterable[Analysezeile]) -> tuple[list[float], int]:
    """Drehmomente ohne Überlaufcode/kein Moment, plus Anzahl ausgeschlossener Werte."""
    werte: list[float] = []
    ausgeschlossen = 0
    for z in zeilen:
        if z.merkmale.ist_ueberlauf_drehmoment or z.merkmale.ist_kein_moment:
            ausgeschlossen += 1
        else:
            werte.append(z.roh.drehmoment_ist)
    return werte, ausgeschlossen


def winkelwerte(zeilen: Iterable[Analysezeile]) -> tuple[list[float], int]:
    werte: list[float] = []
    ausgeschlossen = 0
    for z in zeilen:
        if z.merkmale.ist_ueberlauf_winkel:
            ausgeschlossen += 1
        else:
            werte.append(z.roh.winkel_ist)
    return werte, ausgeschlossen


class Intervall(StrEnum):
    TAG = "tag"
    WOCHE = "woche"


def fensterbeginn(zeitpunkt: datetime, intervall: Intervall) -> date:
    tag = zeitpunkt.date()
    if intervall is Intervall.WOCHE:
        return tag - timedelta(days=tag.weekday())  # Montag der Kalenderwoche
    return tag


def fensterlaenge(intervall: Intervall) -> timedelta:
    return timedelta(days=7 if intervall is Intervall.WOCHE else 1)


def zeitfenster(
    zeilen: Iterable[Analysezeile], intervall: Intervall
) -> dict[date, list[Analysezeile]]:
    """Zeilen je Tag bzw. Kalenderwoche; Fenster ohne Daten fehlen (Lücken ≠ Ausfall)."""
    fenster: dict[date, list[Analysezeile]] = {}
    for z in zeilen:
        fenster.setdefault(fensterbeginn(z.roh.produktionszeitpunkt, intervall), []).append(z)
    return dict(sorted(fenster.items()))
