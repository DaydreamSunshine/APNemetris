"""Stufe 1: feste Merkmale und Plausibilisierung je Erstversuch (rein, ohne DB).

Überlaufcodes werden markiert, nicht entfernt. Grenzwerte stammen aus der
Konfiguration, mit der der Vorgang geliefert wurde.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from app.services.analyse.regelwerk import PARAMETER

SPS_NOK = "N"
# Toleranz für den Vergleich mit Überlaufcodes (Werte sind mit 2 Nachkommastellen geliefert).
_EPSILON = 1e-6


class Richtung(StrEnum):
    UNTER = "unter"
    INNERHALB = "innerhalb"
    UEBER = "ueber"


@dataclass(frozen=True, slots=True)
class Rohvorgang:
    """Erstversuch (Status 10) eines Schraubfalls samt Kontext und Grenzwerten."""

    schraubfall_id: int
    produkt_id: int
    produkt_kennung: str
    produktionszeitpunkt: datetime
    ingestion_batch: str
    variante: str
    traeger: str
    schraubstelle: str
    station: str
    station_sps: str
    konfiguration_id: int
    beschreibung: str
    sequenznummer: int
    sps_status: str
    versuchsanzahl: int
    drehmoment_ist: float
    drehmoment_status: str
    winkel_ist: float
    winkel_status: str
    drehmoment_min: float
    drehmoment_max: float
    winkel_min: float
    winkel_max: float
    # SPS-Status des Endergebnisses (Status 00); None, solange es nicht geliefert wurde.
    endergebnis_sps_status: str | None


@dataclass(frozen=True, slots=True)
class Merkmale:
    drehmoment_abweichung: float  # ist − min; negativ = Unterschreitung
    drehmoment_richtung: Richtung
    winkel_richtung: Richtung
    ist_ueberlauf_winkel: bool
    ist_ueberlauf_drehmoment: bool
    ist_kein_moment: bool
    ist_doppelsequenz: bool
    ist_nok: bool
    ist_nacharbeit: bool
    endergebnis_nok: bool | None

    @property
    def ist_ueberlauf(self) -> bool:
        return self.ist_ueberlauf_winkel or self.ist_ueberlauf_drehmoment or self.ist_kein_moment

    @property
    def ist_fttq(self) -> bool:
        return not self.ist_nacharbeit


def _richtung(wert: float, minimum: float, maximum: float) -> Richtung:
    if wert < minimum:
        return Richtung.UNTER
    if wert > maximum:
        return Richtung.UEBER
    return Richtung.INNERHALB


def merkmale_bilden(v: Rohvorgang) -> Merkmale:
    p = PARAMETER
    return Merkmale(
        drehmoment_abweichung=v.drehmoment_ist - v.drehmoment_min,
        drehmoment_richtung=_richtung(v.drehmoment_ist, v.drehmoment_min, v.drehmoment_max),
        winkel_richtung=_richtung(v.winkel_ist, v.winkel_min, v.winkel_max),
        ist_ueberlauf_winkel=v.winkel_ist >= p.ueberlauf_winkel_grad - _EPSILON,
        # 99,99 ist nur dann ein Überlaufcode, wenn er über dem Maximum der Stelle liegt;
        # an Stellen mit Band um 100 Nm ist 99,99 ein regulärer Messwert.
        ist_ueberlauf_drehmoment=(
            abs(v.drehmoment_ist - p.ueberlauf_drehmoment_nm) < _EPSILON
            and v.drehmoment_ist > v.drehmoment_max
        ),
        ist_kein_moment=abs(v.drehmoment_ist - p.kein_moment_nm) < _EPSILON,
        ist_doppelsequenz=v.sequenznummer > p.sequenz_regulaer_max,
        ist_nok=v.sps_status == SPS_NOK,
        ist_nacharbeit=v.versuchsanzahl > 1,
        endergebnis_nok=(
            None if v.endergebnis_sps_status is None else v.endergebnis_sps_status == SPS_NOK
        ),
    )
