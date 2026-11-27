"""Analysezeilen, Filter, Dimensionen und Vergleichsbasis (Stufe 0, rein).

Eine Analysezeile ist ein Erstversuch mit Merkmalen (Stufe 1) und Klasse (Stufe 2).
Der Datenumfang ist standardmäßig der gesamte Bestand; Zeitraum und Datenwelle
grenzen das Analysefenster ein, Dimensionen (Stelle, Gruppe, Variante, Träger)
grenzen Fenster und Vergleichsbasis gleichermaßen ein.
"""

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import StrEnum

from app.services.analyse.klassifikation import klassifiziere
from app.services.analyse.merkmale import Merkmale, Rohvorgang, merkmale_bilden
from app.services.analyse.regelwerk import Qualitaetsklasse

HISTORISCH_PRAEFIX = "historical"


@dataclass(frozen=True, slots=True)
class Analysezeile:
    roh: Rohvorgang
    merkmale: Merkmale
    klasse: Qualitaetsklasse


def analysezeilen_bilden(vorgaenge: Iterable[Rohvorgang]) -> list[Analysezeile]:
    zeilen = []
    for v in vorgaenge:
        m = merkmale_bilden(v)
        zeilen.append(Analysezeile(v, m, klassifiziere(m)))
    # Feste Reihenfolge: chronologisch, Gleichstand nach Schraubfall-ID.
    zeilen.sort(key=lambda z: (z.roh.produktionszeitpunkt, z.roh.schraubfall_id))
    return zeilen


class Dimension(StrEnum):
    GESAMT = "gesamt"
    SCHRAUBSTELLE = "schraubstelle"
    PROZESSGRUPPE = "prozessgruppe"
    PRODUKTVARIANTE = "produktvariante"
    WERKSTUECKTRAEGER = "werkstuecktraeger"


DIMENSION_BEZEICHNUNG: dict[Dimension, str] = {
    Dimension.GESAMT: "Gesamt",
    Dimension.SCHRAUBSTELLE: "Schraubstelle",
    Dimension.PROZESSGRUPPE: "Prozessgruppe",
    Dimension.PRODUKTVARIANTE: "Variante",
    Dimension.WERKSTUECKTRAEGER: "Werkstückträger",
}

_DIMENSIONSWERT: dict[Dimension, Callable[[Analysezeile], str]] = {
    Dimension.GESAMT: lambda z: "",
    Dimension.SCHRAUBSTELLE: lambda z: z.roh.schraubstelle,
    # Prozessgruppe = logische Station (nicht die SPS, vgl. First_Analysis A-08).
    Dimension.PROZESSGRUPPE: lambda z: z.roh.station,
    Dimension.PRODUKTVARIANTE: lambda z: z.roh.variante,
    Dimension.WERKSTUECKTRAEGER: lambda z: z.roh.traeger,
}


def dimensionswert(zeile: Analysezeile, dimension: Dimension) -> str:
    return _DIMENSIONSWERT[dimension](zeile)


def kontext_bezeichnung(dimension: Dimension, kennung: str) -> str:
    if dimension is Dimension.GESAMT:
        return "Gesamt"
    if dimension is Dimension.PROZESSGRUPPE:
        return f"Prozessgruppe Station {kennung}"
    return f"{DIMENSION_BEZEICHNUNG[dimension]} {kennung}"


_ZIFFERN = re.compile(r"(\d+)")


def natuerlicher_schluessel(text: str) -> tuple[tuple[int, int | str], ...]:
    """Sortiert „A-FS-7" vor „A-FS-10"."""
    return tuple(
        (0, int(teil)) if teil.isdigit() else (1, teil) for teil in _ZIFFERN.split(text) if teil
    )


def gruppieren(
    zeilen: Iterable[Analysezeile], dimension: Dimension
) -> dict[str, list[Analysezeile]]:
    gruppen: dict[str, list[Analysezeile]] = {}
    for z in zeilen:
        gruppen.setdefault(dimensionswert(z, dimension), []).append(z)
    return {k: gruppen[k] for k in sorted(gruppen, key=natuerlicher_schluessel)}


class Basis(StrEnum):
    """Vergleichsbasis für den Referenzwert."""

    GESAMT = "gesamt"  # gesamter Datenbestand (Standard laut Analysekonzept)
    REST = "rest"  # Komplement des Fensters
    VORHER = "vorher"  # alle Daten vor Beginn des Fensters (rollierende Referenz)
    HISTORISCH = "historisch"  # historische Lieferung (August)
    BESTE_NOK = "beste_nok"  # Woche mit niedrigster NOK-Rate im gesamten Bestand
    SCHLECHTESTE_NOK = "schlechteste_nok"  # Woche mit höchster NOK-Rate im gesamten Bestand
    BESTE_FTTQ = "beste_fttq"  # Woche mit höchstem FTTQ im gesamten Bestand
    SCHLECHTESTE_FTTQ = "schlechteste_fttq"  # Woche mit niedrigstem FTTQ im gesamten Bestand


BASIS_BESCHREIBUNG: dict[Basis, str] = {
    Basis.GESAMT: "gesamter Datenbestand",
    Basis.REST: "alle Daten außerhalb des Fensters",
    Basis.VORHER: "alle Daten vor Beginn des Fensters",
    Basis.HISTORISCH: "historische Referenzlieferung",
    Basis.BESTE_NOK: "beste Woche (niedrigste NOK-Rate im gesamten Datenbestand)",
    Basis.SCHLECHTESTE_NOK: "schlechteste Woche (höchste NOK-Rate im gesamten Datenbestand)",
    Basis.BESTE_FTTQ: "beste Woche (höchster FTTQ im gesamten Datenbestand)",
    Basis.SCHLECHTESTE_FTTQ: "schlechteste Woche (niedrigster FTTQ im gesamten Datenbestand)",
}

_WOCHENBASEN = (
    Basis.BESTE_NOK,
    Basis.SCHLECHTESTE_NOK,
    Basis.BESTE_FTTQ,
    Basis.SCHLECHTESTE_FTTQ,
)


@dataclass(frozen=True)
class Datenfilter:
    von: date | None = None
    bis: date | None = None  # einschließlich
    batch: str | None = None
    schraubstelle: str | None = None
    prozessgruppe: str | None = None
    produktvariante: str | None = None
    werkstuecktraeger: str | None = None

    @property
    def hat_fenster(self) -> bool:
        return self.von is not None or self.bis is not None or self.batch is not None

    def passt_dimension(self, z: Analysezeile) -> bool:
        r = z.roh
        return (
            (self.schraubstelle is None or r.schraubstelle == self.schraubstelle)
            and (self.prozessgruppe is None or r.station == self.prozessgruppe)
            and (self.produktvariante is None or r.variante == self.produktvariante)
            and (self.werkstuecktraeger is None or r.traeger == self.werkstuecktraeger)
        )

    def passt_fenster(self, z: Analysezeile) -> bool:
        zeitpunkt = z.roh.produktionszeitpunkt
        if self.von is not None and zeitpunkt < datetime.combine(self.von, time.min):
            return False
        if self.bis is not None and zeitpunkt >= datetime.combine(
            self.bis + timedelta(days=1), time.min
        ):
            return False
        return self.batch is None or z.roh.ingestion_batch == self.batch

    def beschreibung(self) -> dict[str, str]:
        werte = {
            "von": self.von.isoformat() if self.von else None,
            "bis": self.bis.isoformat() if self.bis else None,
            "batch": self.batch,
            "schraubstelle": self.schraubstelle,
            "prozessgruppe": self.prozessgruppe,
            "produktvariante": self.produktvariante,
            "werkstuecktraeger": self.werkstuecktraeger,
        }
        return {k: v for k, v in werte.items() if v is not None}


def fenster_waehlen(zeilen: Sequence[Analysezeile], f: Datenfilter) -> list[Analysezeile]:
    return [z for z in zeilen if f.passt_dimension(z) and f.passt_fenster(z)]


def basis_waehlen(
    zeilen: Sequence[Analysezeile],
    f: Datenfilter,
    basis: Basis,
    fenster: Sequence[Analysezeile],
) -> list[Analysezeile]:
    if basis in _WOCHENBASEN:
        return _woche_waehlen(zeilen, f, basis)
    if basis is Basis.GESAMT:
        return [z for z in zeilen if f.passt_dimension(z)]
    if basis is Basis.REST:
        if not f.hat_fenster:
            return []
        return [z for z in zeilen if f.passt_dimension(z) and not f.passt_fenster(z)]
    if basis is Basis.VORHER:
        if not fenster:
            return []
        beginn = fenster[0].roh.produktionszeitpunkt
        return [z for z in zeilen if f.passt_dimension(z) and z.roh.produktionszeitpunkt < beginn]
    return [
        z
        for z in zeilen
        if f.passt_dimension(z) and z.roh.ingestion_batch.startswith(HISTORISCH_PRAEFIX)
    ]


def _woche_waehlen(
    zeilen: Sequence[Analysezeile], f: Datenfilter, basis: Basis
) -> list[Analysezeile]:
    """Zeilen der besten bzw. schlechtesten Woche im gesamten Datenbestand.

    Die Woche wird über den gesamten (nur nach Dimension gefilterten) Bestand bestimmt,
    nicht über das gewählte Zeitfenster.
    """
    kandidaten = [z for z in zeilen if f.passt_dimension(z)]
    if not kandidaten:
        return []
    merkmal = "ist_fttq" if basis in (Basis.BESTE_FTTQ, Basis.SCHLECHTESTE_FTTQ) else "ist_nok"
    je_woche: dict[tuple[int, int], list[Analysezeile]] = {}
    for z in kandidaten:
        jahr, woche, _ = z.roh.produktionszeitpunkt.isocalendar()
        je_woche.setdefault((jahr, woche), []).append(z)

    def anteil(gruppe: list[Analysezeile]) -> float:
        return sum(1 for z in gruppe if getattr(z.merkmale, merkmal)) / len(gruppe)

    ranking = sorted(je_woche.items(), key=lambda e: (anteil(e[1]), e[0]))
    hoechste = basis is Basis.SCHLECHTESTE_NOK or basis is Basis.BESTE_FTTQ
    gewaehlt = ranking[-1] if hoechste else ranking[0]
    return gewaehlt[1]


def zeitraum(zeilen: Sequence[Analysezeile]) -> tuple[datetime | None, datetime | None]:
    """Erster und letzter Produktionszeitpunkt; erwartet chronologisch sortierte Zeilen."""
    if not zeilen:
        return None, None
    return zeilen[0].roh.produktionszeitpunkt, zeilen[-1].roh.produktionszeitpunkt
