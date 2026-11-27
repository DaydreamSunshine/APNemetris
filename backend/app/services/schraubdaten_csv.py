"""Einlesen und Validieren der Schraubdaten-CSV (Format, Typen, Wertebereiche).

Fachliche Widersprüche (Status vs. Grenzwerte vs. Versuchsanzahl) werden hier bewusst
nicht geprüft: sie sind gewollt und werden unverändert übernommen.
"""

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import datetime

# CSV-Spalte (wie geliefert) -> interner Feldname, in Lieferreihenfolge.
SPALTEN_ZUORDNUNG: dict[str, str] = {
    "production_timestamp": "produktionszeitpunkt",
    "ingestion_batch": "ingestion_batch",
    "product_id": "produkt_kennung",
    "product_variant": "variantenkennung",
    "fixture_carrier": "traegerkennung",
    "screw_point_id": "schraubstellen_kennung",
    "position_number": "positionsnummer",
    "sequence_number": "sequenznummer",
    "station": "stationsnummer",
    "station_plc": "station_sps",
    "description": "beschreibung",
    "status": "status",
    "plc_status": "sps_status",
    "attempt_count": "versuchsanzahl",
    "torque_min_nm": "drehmoment_min_nm",
    "torque_max_nm": "drehmoment_max_nm",
    "torque_actual_nm": "drehmoment_ist_nm",
    "torque_status": "drehmoment_status",
    "angle_min_deg": "winkel_min_grad",
    "angle_max_deg": "winkel_max_grad",
    "angle_actual_deg": "winkel_ist_grad",
    "angle_status": "winkel_status",
}
SPALTEN = tuple(SPALTEN_ZUORDNUNG)
FELDNAMEN = tuple(SPALTEN_ZUORDNUNG.values())
TRENNZEICHEN = ";"
# Lieferungen sind UTF-8 mit Byte-Reihenfolge-Markierung (BOM) und tragen die Endung .csv.
DATEIENDUNG = ".csv"
BOM = b"\xef\xbb\xbf"

_GANZZAHL = re.compile(r"^\d+$")
_DEZIMALZAHL = re.compile(r"^-?\d+(,\d+)?$")

_ERLAUBTE_WERTE = {
    "status": ("10", "00"),
    "plc_status": ("I", "N"),
    "torque_status": ("00", "01"),
    "angle_status": ("00", "01"),
}
_PFLICHTTEXTE = (
    "ingestion_batch",
    "product_id",
    "product_variant",
    "fixture_carrier",
    "screw_point_id",
    "station",
    "station_plc",
    "description",
)


@dataclass(frozen=True)
class SchraubdatenZeile:
    """Eine gültige, typisierte Datenzeile."""

    produktionszeitpunkt: datetime
    ingestion_batch: str
    produkt_kennung: str
    variantenkennung: str
    traegerkennung: str
    schraubstellen_kennung: str
    positionsnummer: int
    sequenznummer: int
    stationsnummer: str
    station_sps: str
    beschreibung: str
    status: str
    sps_status: str
    versuchsanzahl: int
    drehmoment_min_nm: float
    drehmoment_max_nm: float
    drehmoment_ist_nm: float
    drehmoment_status: str
    winkel_min_grad: float
    winkel_max_grad: float
    winkel_ist_grad: float
    winkel_status: str


@dataclass
class GeleseneZeile:
    """Jede Datenzeile der Datei, gültig oder nicht – nichts wird verworfen."""

    zeilennummer: int
    rohtext: str
    # Feldwerte als Text, wie geliefert (interner Feldname -> Wert); fehlende Felder: None.
    rohwerte: dict[str, str | None]
    daten: SchraubdatenZeile | None
    fehler: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class EingeleseneDatei:
    zeilen: list[GeleseneZeile]
    # Gesetzt, wenn die Datei als Ganzes nicht nach Schema lesbar ist (Kodierung, Kopfzeile).
    dateifehler: str | None = None


def csv_einlesen(inhalt: bytes) -> EingeleseneDatei:
    try:
        text = inhalt.decode("utf-8-sig")
    except UnicodeDecodeError as fehler:
        return EingeleseneDatei([], f"Datei ist kein UTF-8: {fehler}")

    zeilen_text = text.splitlines()
    if not zeilen_text:
        return EingeleseneDatei([], "Datei ist leer")

    kopf = [spalte.strip() for spalte in _felder(zeilen_text[0])]
    dateifehler = None if tuple(kopf) == SPALTEN else _kopfzeile_beschreiben(kopf)

    zeilen: list[GeleseneZeile] = []
    for zeilennummer, rohtext in enumerate(zeilen_text[1:], start=2):
        if not rohtext.strip():
            continue  # Leerzeile, z. B. am Dateiende
        felder = _felder(rohtext)
        rohwerte: dict[str, str | None] = {
            name: (felder[i] if i < len(felder) else None) for i, name in enumerate(FELDNAMEN)
        }
        zeile = GeleseneZeile(zeilennummer, rohtext, rohwerte, None)
        if dateifehler is not None:
            zeile.fehler.append("Kopfzeile ungültig; Zeile nicht ausgewertet")
        elif len(felder) != len(SPALTEN):
            zeile.fehler.append(f"{len(felder)} statt {len(SPALTEN)} Felder")
        else:
            werte = dict(zip(SPALTEN, felder, strict=True))
            ergebnis = _zeile_umwandeln(werte)
            if isinstance(ergebnis, SchraubdatenZeile):
                zeile.daten = ergebnis
            else:
                zeile.fehler.extend(ergebnis)
        zeilen.append(zeile)
    return EingeleseneDatei(zeilen, dateifehler)


def upload_pruefen(dateiname: str, inhalt: bytes) -> list[str]:
    """Prüft eine hochgeladene CSV-Datei auf Endung, UTF-8-BOM und Spaltenanzahl.

    Liefert alle Beanstandungen als Text; eine leere Liste bedeutet, die Datei darf
    übernommen werden. Die fachliche Prüfung der Zeilen (Typen, Werte) erfolgt
    weiterhin beim Import.
    """
    fehler: list[str] = []
    if not dateiname.lower().endswith(DATEIENDUNG):
        fehler.append(f"Dateiendung: erwartet wird eine {DATEIENDUNG}-Datei")
    if not inhalt.startswith(BOM):
        fehler.append("UTF-8-BOM: die Datei beginnt nicht mit der Byte-Reihenfolge-Markierung")
    spalten = _kopfspalten(inhalt)
    if spalten is None:
        fehler.append("Kodierung: die Kopfzeile ist nicht als UTF-8 lesbar")
    elif len(spalten) != len(SPALTEN):
        fehler.append(f"Spaltenanzahl: {len(spalten)} statt {len(SPALTEN)}")
    return fehler


def _kopfspalten(inhalt: bytes) -> list[str] | None:
    """Spalten der ersten Zeile; None, wenn der Inhalt nicht UTF-8-dekodierbar ist."""
    try:
        text = inhalt.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    zeilen = text.splitlines()
    if not zeilen:
        return []
    return [spalte.strip() for spalte in _felder(zeilen[0])]


def _felder(zeile: str) -> list[str]:
    return next(csv.reader(io.StringIO(zeile), delimiter=TRENNZEICHEN), [])


def _kopfzeile_beschreiben(kopf: list[str]) -> str:
    fehlend = [s for s in SPALTEN if s not in kopf]
    unbekannt = [s for s in kopf if s not in SPALTEN]
    teile = ["Kopfzeile entspricht nicht dem erwarteten Schema"]
    if fehlend:
        teile.append(f"fehlend: {', '.join(fehlend)}")
    if unbekannt:
        teile.append(f"unbekannt: {', '.join(unbekannt)}")
    if not fehlend and not unbekannt:
        teile.append("Spaltenreihenfolge abweichend")
    return "; ".join(teile)


class _Pruefer:
    """Sammelt alle Fehler einer Zeile, statt beim ersten abzubrechen."""

    def __init__(self, werte: dict[str, str]) -> None:
        self._werte = werte
        self.fehler: list[str] = []

    def text(self, spalte: str) -> str:
        wert = self._werte[spalte].strip()
        if not wert:
            self.fehler.append(f"{spalte}: leer")
        return wert

    def auswahl(self, spalte: str) -> str:
        wert = self._werte[spalte].strip()
        erlaubt = _ERLAUBTE_WERTE[spalte]
        if wert not in erlaubt:
            self.fehler.append(f"{spalte}: '{wert}' nicht in {', '.join(erlaubt)}")
        return wert

    def ganzzahl(self, spalte: str) -> int:
        wert = self._werte[spalte].strip()
        if not _GANZZAHL.match(wert):
            self.fehler.append(f"{spalte}: '{wert}' ist keine Ganzzahl")
            return 0
        return int(wert)

    def dezimalzahl(self, spalte: str) -> float:
        wert = self._werte[spalte].strip()
        if not _DEZIMALZAHL.match(wert):
            self.fehler.append(f"{spalte}: '{wert}' ist keine Dezimalzahl mit Komma")
            return 0.0
        return float(wert.replace(",", "."))

    def zeitpunkt(self, spalte: str) -> datetime:
        wert = self._werte[spalte].strip()
        try:
            zeitpunkt = datetime.fromisoformat(wert)
        except ValueError:
            self.fehler.append(f"{spalte}: '{wert}' ist kein ISO-8601-Zeitstempel")
            return datetime.min
        if zeitpunkt.tzinfo is not None:
            self.fehler.append(f"{spalte}: '{wert}' enthält eine Zeitzone")
        return zeitpunkt


def _zeile_umwandeln(werte: dict[str, str]) -> SchraubdatenZeile | list[str]:
    p = _Pruefer(werte)
    texte = {spalte: p.text(spalte) for spalte in _PFLICHTTEXTE}
    zeile = SchraubdatenZeile(
        produktionszeitpunkt=p.zeitpunkt("production_timestamp"),
        ingestion_batch=texte["ingestion_batch"],
        produkt_kennung=texte["product_id"],
        variantenkennung=texte["product_variant"],
        traegerkennung=texte["fixture_carrier"],
        schraubstellen_kennung=texte["screw_point_id"],
        positionsnummer=p.ganzzahl("position_number"),
        sequenznummer=p.ganzzahl("sequence_number"),
        stationsnummer=texte["station"],
        station_sps=texte["station_plc"],
        beschreibung=texte["description"],
        status=p.auswahl("status"),
        sps_status=p.auswahl("plc_status"),
        versuchsanzahl=p.ganzzahl("attempt_count"),
        drehmoment_min_nm=p.dezimalzahl("torque_min_nm"),
        drehmoment_max_nm=p.dezimalzahl("torque_max_nm"),
        drehmoment_ist_nm=p.dezimalzahl("torque_actual_nm"),
        drehmoment_status=p.auswahl("torque_status"),
        winkel_min_grad=p.dezimalzahl("angle_min_deg"),
        winkel_max_grad=p.dezimalzahl("angle_max_deg"),
        winkel_ist_grad=p.dezimalzahl("angle_actual_deg"),
        winkel_status=p.auswahl("angle_status"),
    )
    return p.fehler or zeile
