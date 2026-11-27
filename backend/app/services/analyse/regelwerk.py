"""Versioniertes Regelwerk: Version, Methodik-Parameter, Klassen, Regel- und Korrelationskatalog.

Die Anwendung kodiert nur die Methodik. Grenzwerte stammen aus den Daten
(`schraubstellen_konfigurationen`), Referenzwerte werden aus dem Datenbestand berechnet.
Signifikanzniveaus und Mindestfallzahlen sind Teil der Methodik und deshalb hier
zentral und versioniert festgelegt. Jede Änderung an Regeln oder Parametern erhöht
`REGELWERK_VERSION` (SemVer); sie stempelt jede Analyseantwort und jeden Alarm.
"""

from dataclasses import dataclass, fields
from enum import StrEnum
from functools import cache

from app.models.alarm import Schweregrad
from app.services.analyse.statistik import z_fuer_alpha

REGELWERK_VERSION = "1.0.0"


@dataclass(frozen=True)
class Parameter:
    # Stufe 1: Überlaufcodes (größte darstellbare Zahl) und „kein Moment".
    ueberlauf_winkel_grad: float = 999.99
    ueberlauf_drehmoment_nm: float = 99.99
    kein_moment_nm: float = 0.0
    # Normale Sequenz: Erstversuch 1, Endergebnis 2; darüber = zweiter Durchlauf (M7).
    sequenz_regulaer_max: int = 2
    # Stufe 4: zweiseitige Signifikanzniveaus (einzelner Vergleich: |z| ≥ 1,96 bzw. ≥ 3,29).
    # Bei Varianten und Werkstückträgern (viele kleine Gruppen) Bonferroni: alpha / Gruppen.
    alpha_warnung: float = 0.05
    alpha_kritisch: float = 0.001
    # Mindestfallzahl (Erstversuche) je Fenster und Vergleichsbasis.
    n_min: int = 100
    # Mindestzahl erwarteter Ereignisse, damit ein Anteilstest belastbar ist.
    min_erwartete_ereignisse: float = 5.0
    # Trend: Mindestzahl Zeitfenster (Wochen) mit Daten.
    trend_min_fenster: int = 4
    # Drift: Mindestverschiebung des Medians als Anteil der Toleranzbreite.
    drift_min_anteil_toleranz: float = 0.05
    # Clustering: ab dieser Zahl NOK je Produkt gilt ein Produkt als Cluster.
    cluster_min_nok_je_produkt: int = 2
    # Rundung aller ausgegebenen Werte (Anteile bzw. Messwerte).
    rundung_anteil: int = 6
    rundung_wert: int = 4


PARAMETER = Parameter()

PARAMETER_BESCHREIBUNG: dict[str, str] = {
    "ueberlauf_winkel_grad": "Winkel ≥ diesem Wert = Überlaufcode (Messbereich überschritten)",
    "ueberlauf_drehmoment_nm": "Drehmoment = diesem Wert und über Maximum = Überlaufcode",
    "kein_moment_nm": "Drehmoment = diesem Wert = kein Moment aufgebaut",
    "sequenz_regulaer_max": "Höchste reguläre Sequenznummer; darüber = zweiter Durchlauf (M7)",
    "alpha_warnung": "Signifikanzniveau Warnung (zweiseitig; einzeln |z| ≥ 1,96)",
    "alpha_kritisch": "Signifikanzniveau Kritisch (zweiseitig; einzeln |z| ≥ 3,29)",
    "n_min": "Mindestfallzahl (Erstversuche) für Fenster und Vergleichsbasis",
    "min_erwartete_ereignisse": "Mindestzahl erwarteter Ereignisse für einen belastbaren Test",
    "trend_min_fenster": "Mindestzahl Wochen mit Daten für Trendaussagen",
    "drift_min_anteil_toleranz": "Mindest-Medianverschiebung als Anteil der Toleranzbreite",
    "cluster_min_nok_je_produkt": "Ab dieser NOK-Zahl je Produkt zählt es als Cluster",
    "rundung_anteil": "Nachkommastellen für Anteile (0…1)",
    "rundung_wert": "Nachkommastellen für Messwerte und Prüfgrößen",
}


def parameter_liste() -> list[tuple[str, float | int, str]]:
    return [
        (f.name, getattr(PARAMETER, f.name), PARAMETER_BESCHREIBUNG[f.name])
        for f in fields(PARAMETER)
    ]


class Bewertung(StrEnum):
    GUT = "gut"
    SCHLECHT = "schlecht"
    WARNUNG = "warnung"
    HINWEIS = "hinweis"


class Qualitaetsklasse(StrEnum):
    OK = "OK"
    NOK_UEBERLAUF = "NOK_UEBERLAUF"
    NOK_DURCHGEDREHT = "NOK_DURCHGEDREHT"
    NOK_DREHMOMENT_UNTEN = "NOK_DREHMOMENT_UNTEN"
    NOK_DREHMOMENT_OBEN = "NOK_DREHMOMENT_OBEN"
    NOK_WINKEL = "NOK_WINKEL"
    NOK_OHNE_MESSGRUND = "NOK_OHNE_MESSGRUND"
    WINKELGRENZE_OHNE_NOK = "WINKELGRENZE_OHNE_NOK"
    NACHARBEIT_OHNE_MESSNOK = "NACHARBEIT_OHNE_MESSNOK"
    DOPPELSEQUENZ = "DOPPELSEQUENZ"


@dataclass(frozen=True)
class Klassendefinition:
    klasse: Qualitaetsklasse
    modus: str
    bezeichnung: str
    bewertung: Bewertung
    regel: str


# Reihenfolge = Prüfreihenfolge der Klassifikation (erste zutreffende Regel gewinnt).
KLASSEN: tuple[Klassendefinition, ...] = (
    Klassendefinition(
        Qualitaetsklasse.NOK_UEBERLAUF,
        "A-01",
        "Überlauf / kein Moment",
        Bewertung.SCHLECHT,
        "Winkel ≥ 999,99 oder Drehmoment = 99,99 über Maximum oder Drehmoment = 0,0",
    ),
    Klassendefinition(
        Qualitaetsklasse.NOK_DURCHGEDREHT,
        "A-02",
        "Durchgedreht",
        Bewertung.SCHLECHT,
        "Drehmoment < Minimum und Winkel > Maximum",
    ),
    Klassendefinition(
        Qualitaetsklasse.NOK_DREHMOMENT_UNTEN,
        "A-03",
        "Drehmoment unterschritten",
        Bewertung.SCHLECHT,
        "Drehmoment < Minimum, Winkel ≤ Maximum",
    ),
    Klassendefinition(
        Qualitaetsklasse.NOK_DREHMOMENT_OBEN,
        "A-04",
        "Drehmoment überschritten",
        Bewertung.SCHLECHT,
        "Drehmoment > Maximum (bisher nicht beobachtet)",
    ),
    Klassendefinition(
        Qualitaetsklasse.WINKELGRENZE_OHNE_NOK,
        "A-05",
        "Winkelgrenze ohne NOK",
        Bewertung.WARNUNG,
        "Drehmoment im Band, Winkel außerhalb, Anlage meldet I (OK)",
    ),
    Klassendefinition(
        Qualitaetsklasse.NOK_WINKEL,
        "A-06",
        "Winkel-NOK",
        Bewertung.SCHLECHT,
        "Drehmoment im Band, Winkel außerhalb, Anlage meldet N (NOK)",
    ),
    Klassendefinition(
        Qualitaetsklasse.NOK_OHNE_MESSGRUND,
        "A-07",
        "NOK ohne Messgrund",
        Bewertung.SCHLECHT,
        "Anlage meldet N, Drehmoment und Winkel im Band",
    ),
    Klassendefinition(
        Qualitaetsklasse.NACHARBEIT_OHNE_MESSNOK,
        "A-08",
        "Nacharbeit ohne Mess-NOK",
        Bewertung.SCHLECHT,
        "Versuchsanzahl > 1, alles im Band, Anlage meldet I",
    ),
    Klassendefinition(
        Qualitaetsklasse.DOPPELSEQUENZ,
        "A-09",
        "Doppelsequenz",
        Bewertung.HINWEIS,
        "Sonst OK, aber Sequenznummer über regulärem Maximum (zweiter Durchlauf)",
    ),
    Klassendefinition(
        Qualitaetsklasse.OK,
        "A-00",
        "OK",
        Bewertung.GUT,
        "Erstversuch, Drehmoment und Winkel im Band, keine Marke, Versuchsanzahl 1, Anlage I",
    ),
)
KLASSEN_JE_ID: dict[Qualitaetsklasse, Klassendefinition] = {k.klasse: k for k in KLASSEN}


@dataclass(frozen=True)
class Regeldefinition:
    id: str
    titel: str
    typ: str
    eingaben: str
    verfahren: str
    schweregrad: str


REGELN: tuple[Regeldefinition, ...] = (
    Regeldefinition(
        "R-REFERENZ",
        "Veränderung gegenüber Vergleichsbasis",
        "Delta vs. Vergleichsbasis",
        "NOK-Rate, Nacharbeitsquote je Gesamt/Schraubstelle/Prozessgruppe/Variante/Träger",
        "Fenster gegen Vergleichsbasis; Δ absolut und relativ; Signifikanz per "
        "Zweiproportionen-z-Test (R-SIGNIFIKANZ); nur bei n ≥ n_min und genügend "
        "erwarteten Ereignissen.",
        "Verschlechterung p < 0,001 → Kritisch, p < 0,05 → Warnung; Verbesserung p < 0,05 → "
        "Information (nicht für Varianten/Träger); zu wenig Daten → Unbekannt; "
        "Varianten/Träger Bonferroni-korrigiert",
    ),
    Regeldefinition(
        "R-SIGNIFIKANZ",
        "Signifikanzprüfung",
        "Zweiproportionentest",
        "Zähler und Fallzahl von Fenster und Basis",
        "Gepoolter zweiseitiger z-Test; Bestandteil von R-REFERENZ, R-HOTSPOT, R-UEBERLAUF.",
        "liefert z-Wert und p-Wert für das Schweregrad-Mapping",
    ),
    Regeldefinition(
        "R-HOTSPOT",
        "Gruppe auffällig gegenüber dem Rest",
        "Gruppenvergleich",
        "NOK-Rate je Schraubstelle/Prozessgruppe/Variante/Träger im Fenster",
        "Gruppe gegen alle übrigen Gruppen desselben Fensters (z-Test).",
        "nur Überschreitung: p < 0,001 → Kritisch, p < 0,05 → Warnung; "
        "Varianten/Träger Bonferroni-korrigiert",
    ),
    Regeldefinition(
        "R-SCHWELLE",
        "Grenzwertverletzung ohne NOK",
        "Absolutschwelle (Grenzwerte aus den Daten)",
        "Erstversuche der Klasse WINKELGRENZE_OHNE_NOK (A-05) je Schraubstelle",
        "Winkel außerhalb der gelieferten Grenzen, Anlage meldet I.",
        "≥ 1 Fall → Warnung (kein NOK-Alarm)",
    ),
    Regeldefinition(
        "R-TREND",
        "Zeitlicher Trend der NOK-Rate",
        "Zeitreihe",
        "NOK-Rate je Kalenderwoche, Gesamt und je Schraubstelle",
        "Cochran-Armitage-Trendtest über ≥ trend_min_fenster Wochen; gewichtete Steigung je Woche.",
        "steigend p < 0,001 → Kritisch, p < 0,05 → Warnung; fallend p < 0,05 → Information",
    ),
    Regeldefinition(
        "R-CLUSTER",
        "Fehlerhäufung je Produkt",
        "Überdispersion",
        "NOK je Produkt im Fenster",
        "Beobachtete Produkte mit ≥ 2 NOK gegen Erwartung bei Unabhängigkeit "
        "(Poisson-Binomial mit Stellen-Raten des Fensters); Poisson-z.",
        "p < 0,001 → Warnung, p < 0,05 → Information",
    ),
    Regeldefinition(
        "R-UEBERLAUF",
        "Häufung von Überlaufcodes",
        "Überlaufhäufung",
        "Anteil Erstversuche mit Überlaufcode je Schraubstelle",
        "Schraubstelle gegen alle übrigen Stellen des Fensters (z-Test).",
        "p < 0,001 → Kritisch, p < 0,05 → Warnung",
    ),
    Regeldefinition(
        "R-DRIFT",
        "Verschiebung von Winkel oder Drehmoment",
        "Prozesswert-Drift",
        "Median Winkel/Drehmoment je Schraubstelle (ohne Überlaufcodes)",
        "Fenster gegen Vergleichsbasis, Mann-Whitney-U-Test; relevant, wenn die "
        "Medianverschiebung ≥ drift_min_anteil_toleranz der Toleranzbreite ist.",
        "p < 0,001 und relevant → Information (Prozessverschiebung ohne NOK)",
    ),
    Regeldefinition(
        "R-KONFIG",
        "Wechsel der Schraubstellen-Konfiguration",
        "Stammdatenänderung",
        "Konfigurationsversionen je Schraubstelle im Fenster",
        "Mehr als eine Konfiguration je Schraubstelle im Fenster; Abweichungen von der "
        "häufigsten Konfiguration werden benannt.",
        "Grenzwerte abweichend → Warnung; nur Station-SPS/Beschreibung → Information",
    ),
)


@dataclass(frozen=True)
class Korrelationsdefinition:
    id: str
    titel: str
    verfahren: str
    guardrail: str


KORRELATIONEN: tuple[Korrelationsdefinition, ...] = (
    Korrelationsdefinition(
        "K1",
        "Drehmoment ↔ Winkel je Schraubstelle",
        "Pearson und Spearman je Schraubstelle; globaler Wert nur als Vergleich",
        "Überlaufcodes ausgeschlossen; nie über Stellen mitteln (Simpson-Paradox)",
    ),
    Korrelationsdefinition(
        "K2",
        "NOK-Rate ↔ Zeit",
        "Cochran-Armitage-Trendtest über Kalenderwochen",
        "Mindestens trend_min_fenster Wochen mit Daten",
    ),
    Korrelationsdefinition(
        "K3",
        "NOK ↔ Schraubstelle",
        "χ²-Unabhängigkeitstest (2 × k), Cramérs V",
        "Nur Stellen mit n ≥ n_min; Anteil Zellen mit Erwartung < 5 wird ausgewiesen",
    ),
    Korrelationsdefinition(
        "K4",
        "NOK ↔ Werkstückträger",
        "χ²-Unabhängigkeitstest (2 × k), Cramérs V",
        "Nur Träger mit n ≥ n_min; Anteil Zellen mit Erwartung < 5 wird ausgewiesen",
    ),
    Korrelationsdefinition(
        "K5",
        "Fehler-Clustering je Produkt",
        "Beobachtete gegen erwartete Verteilung der NOK je Produkt (Poisson-Binomial)",
        "Erwartung aus Stellen-Raten des Fensters; Dispersionsverhältnis",
    ),
    Korrelationsdefinition(
        "K6",
        "Winkel-/Drehmoment-Drift je Schraubstelle über Zeit",
        "Median je Kalenderwoche; Spearman zwischen Wochenindex und Median",
        "Überlaufcodes ausgeschlossen; mindestens trend_min_fenster Wochen",
    ),
)

HINWEIS_KAUSALITAET = (
    "Korrelation ist keine Kausalität: Die Werte beschreiben gemeinsames Auftreten, "
    "nicht die Ursache."
)


@cache
def z_grenzen(vergleiche: int = 1) -> tuple[float, float]:
    """|z|-Grenzen (Warnung, Kritisch), Bonferroni-korrigiert für `vergleiche` Tests."""
    k = max(1, vergleiche)
    return z_fuer_alpha(PARAMETER.alpha_warnung / k), z_fuer_alpha(PARAMETER.alpha_kritisch / k)


def schweregrad_verschlechterung(z: float, vergleiche: int = 1) -> Schweregrad:
    """Mapping für einen Test, bei dem positives z eine Verschlechterung bedeutet."""
    warnung, kritisch = z_grenzen(vergleiche)
    if z >= kritisch:
        return Schweregrad.KRITISCH
    if z >= warnung:
        return Schweregrad.WARNUNG
    if z <= -warnung:
        return Schweregrad.INFORMATION
    return Schweregrad.NORMAL


SCHWEREGRAD_RANG: dict[Schweregrad, int] = {
    Schweregrad.KRITISCH: 4,
    Schweregrad.WARNUNG: 3,
    Schweregrad.INFORMATION: 2,
    Schweregrad.UNBEKANNT: 1,
    Schweregrad.NORMAL: 0,
}


def runden_anteil(wert: float | None) -> float | None:
    return None if wert is None else round(wert, PARAMETER.rundung_anteil)


def runden_wert(wert: float | None) -> float | None:
    return None if wert is None else round(wert, PARAMETER.rundung_wert)
