"""Stufe 4a: fester, versionierter Auffälligkeits-Regelkatalog (rein) samt Bündelung.

Jede Regel bekommt ein Analysefenster (Zeilen) und dessen Vergleichsbasis und liefert
Treffer mit Beobachtung (Zahlen), Referenzwert, Fallzahl, Begründung und möglichen
Einflussfaktoren. Beobachtung und Interpretation sind getrennt; Interpretationen sind
als Möglichkeit formuliert, nie als Ursache.

Bündelung (keine Folgen nahezu identischer Einzelalarme): gleichgerichtete Treffer
derselben Regel und Kennzahl an mehreren Schraubstellen einer Station werden zu
einem Treffer der Prozessgruppe zusammengefasst; ein Gruppen-Treffer, der nur eine
einzelne Stelle widerspiegelt, entfällt zugunsten des spezifischeren Stellen-Treffers.
Eine gleichgerichtete Nacharbeits-Veränderung wird im NOK-Treffer mitgenannt.
"""

import hashlib
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime

from app.models.alarm import Schweregrad
from app.services.analyse import statistik
from app.services.analyse import texte as t
from app.services.analyse.datensatz import (
    Analysezeile,
    Dimension,
    gruppieren,
    kontext_bezeichnung,
    natuerlicher_schluessel,
    zeitraum,
)
from app.services.analyse.kennzahlen import (
    KENNZAHLEN,
    Intervall,
    Kennzahl,
    Zaehlung,
    drehmomentwerte,
    winkelwerte,
    zaehlen,
    zeitfenster,
)
from app.services.analyse.referenz import Anteilsvergleich, Veraenderung, anteile_vergleichen
from app.services.analyse.regelwerk import (
    PARAMETER,
    REGELN,
    REGELWERK_VERSION,
    SCHWEREGRAD_RANG,
    Qualitaetsklasse,
    schweregrad_verschlechterung,
    z_grenzen,
)

AUFFAELLIG = frozenset({Schweregrad.KRITISCH, Schweregrad.WARNUNG, Schweregrad.INFORMATION})
_REGEL_REIHENFOLGE = {r.id: i for i, r in enumerate(REGELN)}
_DIMENSION_REIHENFOLGE = {d: i for i, d in enumerate(Dimension)}

EINFLUSSFAKTOREN: dict[Dimension, str] = {
    Dimension.GESAMT: "Anlaufkurve, Prozess- oder Programmänderung, Variantenmix, Schraubenlos",
    Dimension.SCHRAUBSTELLE: (
        "Schraubwerkzeug/Schrauber der Station, Schraubenlos, Bauteiltoleranzen, "
        "Variantenmix, Werkstückträger"
    ),
    Dimension.PROZESSGRUPPE: "Gemeinsame Station: Werkzeug, Steuerung (SPS), Schicht/Bediener",
    Dimension.PRODUKTVARIANTE: "Bauteilgeometrie der Variante, Losgröße, Zulieferteile",
    Dimension.WERKSTUECKTRAEGER: "Aufnahme, Verschleiß oder Positionierung des Werkstückträgers",
}


@dataclass(frozen=True)
class Analysefenster:
    id: str  # stabil, z. B. Name der Datenwelle oder Filterbeschreibung
    bezeichnung: str
    zeilen: Sequence[Analysezeile]
    basis: Sequence[Analysezeile]
    basis_beschreibung: str


@dataclass(frozen=True)
class Treffer:
    fenster_id: str
    regel_id: str
    titel_kern: str
    schweregrad: Schweregrad
    kennzahl: str
    einheit: str
    kontext_typ: Dimension
    kontext_kennung: str
    station: str | None
    richtung: str
    aktueller_wert: float
    referenzwert: float | None
    fallzahl: int
    referenz_fallzahl: int | None
    pruefgroesse: float | None
    beginn: datetime
    ende: datetime
    beobachtung: str
    interpretation: str
    einflussfaktoren: str
    begruendung: str
    betroffene: tuple[str, ...] = ()

    @property
    def kontext_bezeichnung(self) -> str:
        return kontext_bezeichnung(self.kontext_typ, self.kontext_kennung)

    @property
    def titel(self) -> str:
        zusatz = f" ({', '.join(self.betroffene)})" if self.betroffene else ""
        return f"{self.titel_kern} – {self.kontext_bezeichnung}{zusatz}"

    @property
    def fingerabdruck(self) -> str:
        teile = (
            REGELWERK_VERSION,
            self.fenster_id,
            self.regel_id,
            self.kennzahl,
            self.kontext_typ.value,
            self.kontext_kennung,
            self.richtung,
        )
        return hashlib.sha256("|".join(teile).encode()).hexdigest()[:32]


def _regel(regel_id: str) -> str:
    regel = next(r for r in REGELN if r.id == regel_id)
    return f"{regel.id} ({regel.titel}): {regel.verfahren} Schweregrad: {regel.schweregrad}."


def _station(zeilen: Sequence[Analysezeile]) -> str | None:
    return zeilen[0].roh.station if zeilen else None


def _zeitraum_text(zeilen: Sequence[Analysezeile]) -> str:
    von, bis = zeitraum(zeilen)
    return f"{t.datum(von)}–{t.datum(bis)}"


def _kontext_phrase(dimension: Dimension, kennung: str) -> str:
    """Präpositionalphrase zum Kontext für vollständige Sätze."""
    if dimension is Dimension.GESAMT:
        return "im Gesamtbestand"
    if dimension is Dimension.SCHRAUBSTELLE:
        return f"an der Schraubstelle {kennung}"
    if dimension is Dimension.PROZESSGRUPPE:
        return f"in der Prozessgruppe Station {kennung}"
    if dimension is Dimension.PRODUKTVARIANTE:
        return f"bei der Variante {kennung}"
    return f"beim Werkstückträger {kennung}"


def _vergleichstext(bezeichnung: str, v: Anteilsvergleich, fenstertext: str, basistext: str) -> str:
    return (
        f"Die {bezeichnung} liegt {fenstertext} bei {t.prozent(v.wert)} "
        f"({t.ganzzahl(v.zaehler)} von {t.ganzzahl(v.fallzahl)} Erstversuchen). "
        f"Zum Vergleich – {basistext}: {t.prozent(v.referenzwert)} "
        f"({t.ganzzahl(v.referenz_zaehler)} von {t.ganzzahl(v.referenz_fallzahl)}). "
        f"Die Differenz beträgt {t.prozentpunkte(v.differenz)}."
    )


def _fehlerzeilen(zeilen: Sequence[Analysezeile], kennzahl: Kennzahl) -> list[Analysezeile]:
    """Zeilen, die den Alarm auslösen (Zähler der Kennzahl), für die Zeitangabe."""
    merkmal = {
        Kennzahl.NOK_RATE: "ist_nok",
        Kennzahl.NACHARBEITSQUOTE: "ist_nacharbeit",
        Kennzahl.UEBERLAUFQUOTE: "ist_ueberlauf",
    }.get(kennzahl)
    if merkmal is None:
        return []
    return [z for z in zeilen if getattr(z.merkmale, merkmal)]


def _anteil_treffer(
    fenster: Analysefenster,
    regel_id: str,
    kennzahl: Kennzahl,
    dimension: Dimension,
    kennung: str,
    zeilen: Sequence[Analysezeile],
    v: Anteilsvergleich,
    titel_kern: str,
    beobachtung: str,
    interpretation: str,
) -> Treffer:
    betroffene_zeilen = _fehlerzeilen(zeilen, kennzahl)
    von, bis = zeitraum(betroffene_zeilen or zeilen)
    assert von is not None and bis is not None
    if dimension is Dimension.SCHRAUBSTELLE:
        station = _station(zeilen)
    else:
        station = kennung if dimension is Dimension.PROZESSGRUPPE else None
    return Treffer(
        fenster_id=fenster.id,
        regel_id=regel_id,
        titel_kern=titel_kern,
        schweregrad=v.schweregrad,
        kennzahl=kennzahl.value,
        einheit="Anteil",
        kontext_typ=dimension,
        kontext_kennung=kennung,
        station=station,
        richtung=v.veraenderung.value,
        aktueller_wert=v.wert or 0.0,
        referenzwert=v.referenzwert,
        fallzahl=v.fallzahl,
        referenz_fallzahl=v.referenz_fallzahl,
        pruefgroesse=v.z_wert,
        beginn=von,
        ende=bis,
        beobachtung=beobachtung,
        interpretation=interpretation,
        einflussfaktoren=EINFLUSSFAKTOREN[dimension],
        begruendung=_regel(regel_id),
    )


def _interpretation_veraenderung(hoeher: bool) -> str:
    if hoeher:
        return (
            "Die Verschlechterung ist statistisch auffällig. Ob ein Prozesseingriff, ein "
            "Material-, Los- oder Variantenwechsel dahintersteht, ist aus den Daten allein "
            "nicht ableitbar."
        )
    return (
        "Die Verbesserung ist statistisch auffällig. Sie kann auf einen Prozesseingriff "
        "oder eine Anlaufkurve hindeuten; belegt ist das durch die Daten nicht."
    )


# Viele kleine Gruppen: Signifikanz Bonferroni-korrigiert, Verbesserungen ohne Alarm.
VIELE_GRUPPEN = frozenset({Dimension.PRODUKTVARIANTE, Dimension.WERKSTUECKTRAEGER})


def mehrfachvergleiche(dimension: Dimension, anzahl_gruppen: int) -> int:
    return max(1, anzahl_gruppen) if dimension in VIELE_GRUPPEN else 1


def _referenztitel(kennzahl: Kennzahl, v: Anteilsvergleich) -> str:
    richtung = "gestiegen" if v.veraenderung is Veraenderung.HOEHER else "gesunken"
    return f"{KENNZAHLEN[kennzahl].bezeichnung} gegenüber Referenz {richtung}"


def _relevant(v: Anteilsvergleich, dimension: Dimension) -> bool:
    if v.schweregrad not in AUFFAELLIG:
        return False
    return not (dimension in VIELE_GRUPPEN and v.veraenderung is Veraenderung.NIEDRIGER)


def regel_referenz(fenster: Analysefenster) -> list[Treffer]:
    if not fenster.basis:
        return []
    treffer: list[Treffer] = []
    for dimension in Dimension:
        basisgruppen = gruppieren(fenster.basis, dimension)
        fenstergruppen = gruppieren(fenster.zeilen, dimension)
        k = mehrfachvergleiche(dimension, len(fenstergruppen))
        for kennung, zeilen in fenstergruppen.items():
            zf = zaehlen(zeilen)
            zb = zaehlen(basisgruppen.get(kennung, []))
            v_nok = _vergleich(zf, zb, Kennzahl.NOK_RATE, k)
            v_na = _vergleich(zf, zb, Kennzahl.NACHARBEITSQUOTE, k)
            fenstertext = f"im Fenster {fenster.bezeichnung}"
            basistext = f"Vergleichsbasis ({fenster.basis_beschreibung})"
            nok_auffaellig = _relevant(v_nok, dimension)
            if nok_auffaellig:
                beobachtung = _vergleichstext("NOK-Rate", v_nok, fenstertext, basistext)
                if _relevant(v_na, dimension) and v_na.veraenderung is v_nok.veraenderung:
                    beobachtung += (
                        f" Die Nacharbeitsquote zeigt in dieselbe Richtung: {t.prozent(v_na.wert)} "
                        f"gegenüber {t.prozent(v_na.referenzwert)}."
                    )
                treffer.append(
                    _anteil_treffer(
                        fenster,
                        "R-REFERENZ",
                        Kennzahl.NOK_RATE,
                        dimension,
                        kennung,
                        zeilen,
                        v_nok,
                        _referenztitel(Kennzahl.NOK_RATE, v_nok),
                        beobachtung,
                        _interpretation_veraenderung(v_nok.veraenderung is Veraenderung.HOEHER),
                    )
                )
            if _relevant(v_na, dimension) and not (
                nok_auffaellig and v_na.veraenderung is v_nok.veraenderung
            ):
                treffer.append(
                    _anteil_treffer(
                        fenster,
                        "R-REFERENZ",
                        Kennzahl.NACHARBEITSQUOTE,
                        dimension,
                        kennung,
                        zeilen,
                        v_na,
                        _referenztitel(Kennzahl.NACHARBEITSQUOTE, v_na),
                        _vergleichstext("Nacharbeitsquote", v_na, fenstertext, basistext),
                        _interpretation_veraenderung(v_na.veraenderung is Veraenderung.HOEHER),
                    )
                )
    return treffer


def _vergleich(zf: Zaehlung, zb: Zaehlung, kennzahl: Kennzahl, vergleiche: int) -> Anteilsvergleich:
    return anteile_vergleichen(
        zf.zaehler(kennzahl),
        zf.fallzahl,
        zb.zaehler(kennzahl),
        zb.fallzahl,
        hoeher_ist_schlechter=KENNZAHLEN[kennzahl].hoeher_ist_schlechter,
        vergleiche=vergleiche,
    )


def _gruppe_gegen_rest(
    fenster: Analysefenster,
    regel_id: str,
    kennzahl: Kennzahl,
    dimensionen: Sequence[Dimension],
    titel_kern: str,
    interpretation: str,
) -> list[Treffer]:
    treffer: list[Treffer] = []
    gesamt = zaehlen(fenster.zeilen)
    for dimension in dimensionen:
        gruppen = gruppieren(fenster.zeilen, dimension)
        k = mehrfachvergleiche(dimension, len(gruppen))
        for kennung, zeilen in gruppen.items():
            z = zaehlen(zeilen)
            x1 = z.zaehler(kennzahl)
            v = anteile_vergleichen(
                x1,
                z.fallzahl,
                gesamt.zaehler(kennzahl) - x1,
                gesamt.fallzahl - z.fallzahl,
                vergleiche=k,
            )
            if v.veraenderung is not Veraenderung.HOEHER or v.schweregrad not in (
                Schweregrad.WARNUNG,
                Schweregrad.KRITISCH,
            ):
                continue
            bezeichnung = KENNZAHLEN[kennzahl].bezeichnung
            beobachtung = _vergleichstext(
                bezeichnung,
                v,
                f"{_kontext_phrase(dimension, kennung)} im Fenster {fenster.bezeichnung}",
                "alle übrigen Gruppen desselben Fensters",
            )
            treffer.append(
                _anteil_treffer(
                    fenster,
                    regel_id,
                    kennzahl,
                    dimension,
                    kennung,
                    zeilen,
                    v,
                    titel_kern,
                    beobachtung,
                    interpretation,
                )
            )
    return treffer


def regel_hotspot(fenster: Analysefenster) -> list[Treffer]:
    return _gruppe_gegen_rest(
        fenster,
        "R-HOTSPOT",
        Kennzahl.NOK_RATE,
        (
            Dimension.SCHRAUBSTELLE,
            Dimension.PROZESSGRUPPE,
            Dimension.PRODUKTVARIANTE,
            Dimension.WERKSTUECKTRAEGER,
        ),
        "NOK-Rate über den übrigen Gruppen",
        "Die Gruppe liegt statistisch auffällig über dem Rest. Das ist ein Hinweis, wo "
        "genauer hingeschaut werden sollte, kein Nachweis einer gruppenspezifischen Ursache.",
    )


def regel_ueberlauf(fenster: Analysefenster) -> list[Treffer]:
    return _gruppe_gegen_rest(
        fenster,
        "R-UEBERLAUF",
        Kennzahl.UEBERLAUFQUOTE,
        (Dimension.SCHRAUBSTELLE,),
        "Überlaufcodes gehäuft",
        "Überlaufcodes (Winkel 999,99, Drehmoment 99,99, kein Moment) treten hier gehäuft "
        'auf. Das passt zu „Schraube nicht gefasst / dreht durch", ist aber nicht belegt.',
    )


def regel_schwelle(fenster: Analysefenster) -> list[Treffer]:
    treffer: list[Treffer] = []
    for kennung, zeilen in gruppieren(fenster.zeilen, Dimension.SCHRAUBSTELLE).items():
        faelle = [z for z in zeilen if z.klasse is Qualitaetsklasse.WINKELGRENZE_OHNE_NOK]
        if not faelle:
            continue
        abstaende = sorted(
            z.roh.winkel_min - z.roh.winkel_ist
            if z.roh.winkel_ist < z.roh.winkel_min
            else z.roh.winkel_ist - z.roh.winkel_max
            for z in faelle
        )
        grenzen = sorted({(z.roh.winkel_min, z.roh.winkel_max) for z in faelle})
        grenztext = ", ".join(f"{t.zahl(a, 1)}–{t.zahl(b, 1)}°" for a, b in grenzen)
        von, bis = zeitraum(faelle)
        assert von is not None and bis is not None
        treffer.append(
            Treffer(
                fenster_id=fenster.id,
                regel_id="R-SCHWELLE",
                titel_kern="Winkelgrenze verletzt ohne NOK",
                schweregrad=Schweregrad.WARNUNG,
                kennzahl="winkelgrenze_ohne_nok",
                einheit="Anteil",
                kontext_typ=Dimension.SCHRAUBSTELLE,
                kontext_kennung=kennung,
                station=_station(zeilen),
                richtung=Veraenderung.HOEHER.value,
                aktueller_wert=len(faelle) / len(zeilen),
                referenzwert=None,
                fallzahl=len(zeilen),
                referenz_fallzahl=None,
                pruefgroesse=None,
                beginn=von,
                ende=bis,
                beobachtung=(
                    f"Im Fenster {fenster.bezeichnung} hatten {t.ganzzahl(len(faelle))} von "
                    f"{t.ganzzahl(len(zeilen))} Erstversuchen einen Winkel außerhalb der "
                    f"gelieferten Grenzen ({grenztext}) bei SPS-Status I (OK). "
                    f"Abstand zur Grenze: Median {t.zahl(statistik.quantil(abstaende, 0.5))}°, "
                    f"maximal {t.zahl(abstaende[-1])}°. Zeitraum {t.datum(von)}–{t.datum(bis)}."
                ),
                interpretation=(
                    "Die Anlage bewertet diese Verschraubungen als OK, obwohl der Winkel die "
                    "Grenze knapp verfehlt. Ob die Winkelgrenze für die SPS-Bewertung relevant "
                    "ist, ist fachlich offen; deshalb nur Warnung."
                ),
                einflussfaktoren="Winkelgrenze nicht SPS-relevant, Grenzwert knapp gewählt, "
                "Messauflösung",
                begruendung=_regel("R-SCHWELLE"),
            )
        )
    return treffer


def _kalenderwoche(beginn: datetime) -> str:
    jahr, woche, _ = beginn.isocalendar()
    return f"KW {woche}/{jahr}"


def regel_trend(fenster: Analysefenster) -> list[Treffer]:
    treffer: list[Treffer] = []
    for dimension in (Dimension.GESAMT, Dimension.SCHRAUBSTELLE):
        for kennung, zeilen in gruppieren(fenster.zeilen, dimension).items():
            wochen = zeitfenster(zeilen, Intervall.WOCHE)
            if len(wochen) < PARAMETER.trend_min_fenster or len(zeilen) < PARAMETER.n_min:
                continue
            zaehlungen = [zaehlen(w) for w in wochen.values()]
            if sum(z.nok for z in zaehlungen) < PARAMETER.min_erwartete_ereignisse:
                continue
            erste = next(iter(wochen))
            punkte = [(beginn - erste).days / 7 for beginn in wochen]
            ergebnis = statistik.cochran_armitage(
                punkte, [z.nok for z in zaehlungen], [z.fallzahl for z in zaehlungen]
            )
            if ergebnis is None:
                continue
            schweregrad = schweregrad_verschlechterung(ergebnis.z)
            if schweregrad not in AUFFAELLIG:
                continue
            steigend = ergebnis.z > 0
            verlauf = "; ".join(
                f"{_kalenderwoche(datetime.combine(beginn, datetime.min.time()))}: "
                f"{t.prozent(z.anteil(Kennzahl.NOK_RATE))} (n = {t.ganzzahl(z.fallzahl)})"
                for beginn, z in zip(wochen, zaehlungen, strict=True)
            )
            nok_zeilen = [z for z in zeilen if z.merkmale.ist_nok]
            von, bis = zeitraum(nok_zeilen or zeilen)
            assert von is not None and bis is not None
            treffer.append(
                Treffer(
                    fenster_id=fenster.id,
                    regel_id="R-TREND",
                    titel_kern=f"NOK-Rate {'steigt' if steigend else 'fällt'} über die Zeit",
                    schweregrad=schweregrad,
                    kennzahl=Kennzahl.NOK_RATE.value,
                    einheit="Anteil",
                    kontext_typ=dimension,
                    kontext_kennung=kennung,
                    station=_station(zeilen) if dimension is Dimension.SCHRAUBSTELLE else None,
                    richtung=(Veraenderung.HOEHER if steigend else Veraenderung.NIEDRIGER).value,
                    aktueller_wert=zaehlungen[-1].anteil(Kennzahl.NOK_RATE) or 0.0,
                    referenzwert=zaehlungen[0].anteil(Kennzahl.NOK_RATE),
                    fallzahl=len(zeilen),
                    referenz_fallzahl=None,
                    pruefgroesse=ergebnis.z,
                    beginn=von,
                    ende=bis,
                    beobachtung=(
                        f"NOK-Rate je Kalenderwoche im Fenster {fenster.bezeichnung}: {verlauf}. "
                        f"Die Veränderung beträgt im Mittel "
                        f"{t.prozentpunkte(ergebnis.steigung)} je Woche. "
                        "Aktueller Wert = letzte Woche, Referenzwert = erste Woche."
                    ),
                    interpretation=(
                        "Die NOK-Rate verändert sich systematisch über die Zeit. Mögliche "
                        "Erklärungen sind eine Anlaufkurve, Verschleiß oder Los- und "
                        "Variantenwechsel; die Daten belegen keine davon."
                    ),
                    einflussfaktoren=EINFLUSSFAKTOREN[dimension],
                    begruendung=_regel("R-TREND"),
                )
            )
    return treffer


@dataclass(frozen=True)
class Clusteranalyse:
    produkte: int
    beobachtet: dict[int, int]  # NOK je Produkt → Anzahl Produkte
    erwartet: dict[int, float]
    beobachtet_ab_schwelle: int
    erwartet_ab_schwelle: float
    beobachtete_varianz: float
    erwartete_varianz: float
    auffaelligste: list[tuple[str, int]]


def clusteranalyse(zeilen: Sequence[Analysezeile]) -> Clusteranalyse | None:
    """Fehlerhäufung je Produkt gegen Unabhängigkeit mit Stellen-Raten (H10)."""
    if not zeilen:
        return None
    raten = {
        kennung: zaehlen(g).anteil(Kennzahl.NOK_RATE) or 0.0
        for kennung, g in gruppieren(zeilen, Dimension.SCHRAUBSTELLE).items()
    }
    je_produkt: dict[int, list[Analysezeile]] = {}
    for z in zeilen:
        je_produkt.setdefault(z.roh.produkt_id, []).append(z)

    schwelle = PARAMETER.cluster_min_nok_je_produkt
    beobachtet: Counter[int] = Counter()
    erwartet: dict[int, float] = {}
    ab_schwelle_e = 0.0
    varianz_e = 0.0
    anzahlen: list[int] = []
    kennungen: list[tuple[str, int]] = []
    for produktzeilen in je_produkt.values():
        p = [raten[z.roh.schraubstelle] for z in produktzeilen]
        anzahl = sum(z.merkmale.ist_nok for z in produktzeilen)
        anzahlen.append(anzahl)
        beobachtet[anzahl] += 1
        kennungen.append((produktzeilen[0].roh.produkt_kennung, anzahl))
        verteilung = statistik.poisson_binomial(p)
        for k, wahrscheinlichkeit in enumerate(verteilung):
            erwartet[k] = erwartet.get(k, 0.0) + wahrscheinlichkeit
        ab_schwelle_e += sum(verteilung[schwelle:])
        varianz_e += sum(q * (1 - q) for q in p)

    mittel = sum(anzahlen) / len(anzahlen)
    varianz_b = sum((a - mittel) ** 2 for a in anzahlen) / len(anzahlen)
    kennungen.sort(key=lambda e: (-e[1], natuerlicher_schluessel(e[0])))
    return Clusteranalyse(
        produkte=len(anzahlen),
        beobachtet=dict(sorted(beobachtet.items())),
        erwartet={k: v for k, v in sorted(erwartet.items()) if v >= 1e-9 or k in beobachtet},
        beobachtet_ab_schwelle=sum(1 for a in anzahlen if a >= schwelle),
        erwartet_ab_schwelle=ab_schwelle_e,
        beobachtete_varianz=varianz_b,
        erwartete_varianz=varianz_e / len(anzahlen),
        auffaelligste=[e for e in kennungen[:5] if e[1] >= schwelle],
    )


def regel_cluster(fenster: Analysefenster) -> list[Treffer]:
    if len(fenster.zeilen) < PARAMETER.n_min:
        return []
    analyse = clusteranalyse(fenster.zeilen)
    if analyse is None:
        return []
    test = statistik.poisson_test(analyse.beobachtet_ab_schwelle, analyse.erwartet_ab_schwelle)
    if test is None or analyse.erwartet_ab_schwelle < 1.0:
        return []
    z_warnung, z_kritisch = z_grenzen()
    if test.z >= z_kritisch:
        schweregrad = Schweregrad.WARNUNG
    elif test.z >= z_warnung:
        schweregrad = Schweregrad.INFORMATION
    else:
        return []
    schwelle = PARAMETER.cluster_min_nok_je_produkt
    faktor = analyse.beobachtet_ab_schwelle / analyse.erwartet_ab_schwelle
    produkte = ", ".join(f"{k} ({a} NOK)" for k, a in analyse.auffaelligste)
    nok_zeilen = [z for z in fenster.zeilen if z.merkmale.ist_nok]
    von, bis = zeitraum(nok_zeilen or fenster.zeilen)
    assert von is not None and bis is not None
    return [
        Treffer(
            fenster_id=fenster.id,
            regel_id="R-CLUSTER",
            titel_kern="Fehler häufen sich je Produkt",
            schweregrad=schweregrad,
            kennzahl="produkte_mit_mehrfach_nok",
            einheit="Produkte",
            kontext_typ=Dimension.GESAMT,
            kontext_kennung="",
            station=None,
            richtung=Veraenderung.HOEHER.value,
            aktueller_wert=float(analyse.beobachtet_ab_schwelle),
            referenzwert=analyse.erwartet_ab_schwelle,
            fallzahl=analyse.produkte,
            referenz_fallzahl=None,
            pruefgroesse=test.z,
            beginn=von,
            ende=bis,
            beobachtung=(
                f"Im Fenster {fenster.bezeichnung} wiesen "
                f"{t.ganzzahl(analyse.beobachtet_ab_schwelle)} von "
                f"{t.ganzzahl(analyse.produkte)} Produkten mindestens {schwelle} NOK auf. "
                f"Bei unabhängigen Fehlern (Stellen-Raten des Fensters) wären "
                f"{t.zahl(analyse.erwartet_ab_schwelle, 1)} zu erwarten, also etwa das "
                f"{t.zahl(faktor, 1)}-Fache. "
                f"Auffälligste Produkte: {produkte or '–'}."
            ),
            interpretation=(
                "NOK an verschiedenen Stellen desselben Produkts treten häufiger gemeinsam auf "
                "als bei Unabhängigkeit. Das kann auf eine gemeinsame Ursache am Bauteil oder "
                "Werkstückträger hindeuten oder ein Effekt der Nacharbeit sein (nicht belegt)."
            ),
            einflussfaktoren="Bauteil/Charge, Werkstückträger, Nacharbeitsablauf, Variante",
            begruendung=_regel("R-CLUSTER"),
        )
    ]


def haeufigste_konfiguration(zeilen: Sequence[Analysezeile]) -> int:
    anzahl = Counter(z.roh.konfiguration_id for z in zeilen)
    return min(anzahl, key=lambda k: (-anzahl[k], k))


def regel_drift(fenster: Analysefenster) -> list[Treffer]:
    if not fenster.basis:
        return []
    messgroessen: tuple[
        tuple[str, str, str, Callable[[Sequence[Analysezeile]], tuple[list[float], int]]], ...
    ] = (
        ("winkel_median", "Winkel", "°", winkelwerte),
        ("drehmoment_median", "Drehmoment", "Nm", drehmomentwerte),
    )
    basisgruppen = gruppieren(fenster.basis, Dimension.SCHRAUBSTELLE)
    treffer: list[Treffer] = []
    for kennung, zeilen in gruppieren(fenster.zeilen, Dimension.SCHRAUBSTELLE).items():
        basis = basisgruppen.get(kennung, [])
        haupt = haeufigste_konfiguration(zeilen)
        k = next(z.roh for z in zeilen if z.roh.konfiguration_id == haupt)
        for kennzahl, name, einheit, werte_von in messgroessen:
            werte_f, _ = werte_von(zeilen)
            werte_b, _ = werte_von(basis)
            if len(werte_f) < PARAMETER.n_min or len(werte_b) < PARAMETER.n_min:
                continue
            median_f = statistik.quantil(sorted(werte_f), 0.5)
            median_b = statistik.quantil(sorted(werte_b), 0.5)
            assert median_f is not None and median_b is not None
            breite = (
                k.winkel_max - k.winkel_min
                if name == "Winkel"
                else k.drehmoment_max - k.drehmoment_min
            )
            differenz = median_f - median_b
            if breite <= 0 or abs(differenz) < PARAMETER.drift_min_anteil_toleranz * breite:
                continue
            test = statistik.mann_whitney(werte_f, werte_b)
            if test is None or abs(test.z) < z_grenzen()[1]:
                continue
            hoeher = differenz > 0
            grenzen = (
                f"{t.zahl(k.winkel_min, 1)}–{t.zahl(k.winkel_max, 1)}°"
                if name == "Winkel"
                else f"{t.zahl(k.drehmoment_min, 1)}–{t.zahl(k.drehmoment_max, 1)} Nm"
            )
            von, bis = zeitraum(zeilen)
            assert von is not None and bis is not None
            treffer.append(
                Treffer(
                    fenster_id=fenster.id,
                    regel_id="R-DRIFT",
                    titel_kern=f"{name} verschoben ({'höher' if hoeher else 'niedriger'})",
                    schweregrad=Schweregrad.INFORMATION,
                    kennzahl=kennzahl,
                    einheit=einheit,
                    kontext_typ=Dimension.SCHRAUBSTELLE,
                    kontext_kennung=kennung,
                    station=_station(zeilen),
                    richtung=(Veraenderung.HOEHER if hoeher else Veraenderung.NIEDRIGER).value,
                    aktueller_wert=median_f,
                    referenzwert=median_b,
                    fallzahl=len(werte_f),
                    referenz_fallzahl=len(werte_b),
                    pruefgroesse=test.z,
                    beginn=von,
                    ende=bis,
                    beobachtung=(
                        f"Der Median des {name}s liegt im Fenster {fenster.bezeichnung} bei "
                        f"{t.zahl(median_f)} {einheit} (n = {t.ganzzahl(len(werte_f))}) gegenüber "
                        f"{t.zahl(median_b)} {einheit} in der Vergleichsbasis "
                        f"({fenster.basis_beschreibung}, n = {t.ganzzahl(len(werte_b))}). "
                        f"Die Verschiebung beträgt {t.zahl(differenz)} {einheit}, das sind "
                        f"{t.prozent(abs(differenz) / breite, 1)} der Toleranzbreite ({grenzen}). "
                        "Überlaufcodes ausgeschlossen."
                    ),
                    interpretation=(
                        "Der Prozesswert hat sich verschoben, liegt aber im Median weiter "
                        "innerhalb der Grenzen. Das kann eine gewollte Programm- oder "
                        "Prozessänderung sein oder ein Frühsignal; fachlich zu klären."
                    ),
                    einflussfaktoren="Schraubprogramm/Sollwerte, Schraubenlos, Reibwerte, "
                    "Variantenmix, Werkzeugwechsel",
                    begruendung=_regel("R-DRIFT"),
                )
            )
    return treffer


def _konfigtext(r: Analysezeile) -> str:
    v = r.roh
    return (
        f'SPS {v.station_sps}, „{v.beschreibung}", Drehmoment {t.zahl(v.drehmoment_min, 1)}–'
        f"{t.zahl(v.drehmoment_max, 1)} Nm, Winkel {t.zahl(v.winkel_min, 1)}–"
        f"{t.zahl(v.winkel_max, 1)}°"
    )


def _grenzen(r: Analysezeile) -> tuple[float, float, float, float]:
    v = r.roh
    return (v.drehmoment_min, v.drehmoment_max, v.winkel_min, v.winkel_max)


def regel_konfiguration(fenster: Analysefenster) -> list[Treffer]:
    treffer: list[Treffer] = []
    for kennung, zeilen in gruppieren(fenster.zeilen, Dimension.SCHRAUBSTELLE).items():
        je_konfiguration: dict[int, list[Analysezeile]] = {}
        for z in zeilen:
            je_konfiguration.setdefault(z.roh.konfiguration_id, []).append(z)
        if len(je_konfiguration) < 2:
            continue
        haupt = haeufigste_konfiguration(zeilen)
        hauptzeile = je_konfiguration[haupt][0]
        abweichend = {k: g for k, g in sorted(je_konfiguration.items()) if k != haupt}
        grenzen_anders = any(_grenzen(g[0]) != _grenzen(hauptzeile) for g in abweichend.values())
        anzahl = sum(len(g) for g in abweichend.values())
        teile = "; ".join(
            f"{_konfigtext(g[0])}: {t.ganzzahl(len(g))} Erstversuche ({_zeitraum_text(g)})"
            for g in abweichend.values()
        )
        von, bis = zeitraum([z for g in abweichend.values() for z in g])
        assert von is not None and bis is not None
        treffer.append(
            Treffer(
                fenster_id=fenster.id,
                regel_id="R-KONFIG",
                titel_kern="Grenzwerte gewechselt"
                if grenzen_anders
                else "Konfiguration gewechselt",
                schweregrad=Schweregrad.WARNUNG if grenzen_anders else Schweregrad.INFORMATION,
                kennzahl="konfigurationswechsel",
                einheit="Erstversuche",
                kontext_typ=Dimension.SCHRAUBSTELLE,
                kontext_kennung=kennung,
                station=_station(zeilen),
                richtung="wechsel",
                aktueller_wert=float(anzahl),
                referenzwert=None,
                fallzahl=len(zeilen),
                referenz_fallzahl=None,
                pruefgroesse=None,
                beginn=von,
                ende=bis,
                beobachtung=(
                    f"Im Fenster {fenster.bezeichnung} liefen {t.ganzzahl(anzahl)} von "
                    f"{t.ganzzahl(len(zeilen))} Erstversuchen mit abweichender Konfiguration: "
                    f"{teile}. Häufigste Konfiguration: {_konfigtext(hauptzeile)} "
                    f"({t.ganzzahl(len(je_konfiguration[haupt]))} Erstversuche)."
                ),
                interpretation=(
                    "Abweichende Grenzwerte verändern die Bewertungsgrundlage dieser "
                    "Verschraubungen; Kennzahlen sind dann nur eingeschränkt vergleichbar."
                    if grenzen_anders
                    else "Die Stelle lief zeitweise über eine andere Steuerung oder mit anderer "
                    "Beschreibung; die Grenzwerte sind unverändert."
                ),
                einflussfaktoren="Programm- oder Variantenumstellung, Stammdatenpflege, "
                "Ausweichsteuerung",
                begruendung=_regel("R-KONFIG"),
            )
        )
    return treffer


REGELFUNKTIONEN: tuple[Callable[[Analysefenster], list[Treffer]], ...] = (
    regel_referenz,
    regel_hotspot,
    regel_schwelle,
    regel_trend,
    regel_cluster,
    regel_ueberlauf,
    regel_drift,
    regel_konfiguration,
)


def _rang(treffer: Treffer) -> tuple[int, float]:
    return (SCHWEREGRAD_RANG[treffer.schweregrad], abs(treffer.pruefgroesse or 0.0))


def _zusammenfassen(stellen: list[Treffer], gruppe: Treffer | None) -> Treffer:
    stellen = sorted(stellen, key=lambda s: natuerlicher_schluessel(s.kontext_kennung))
    vertreter = gruppe or max(stellen, key=_rang)
    station = stellen[0].station or ""
    schweregrad = max((s.schweregrad for s in stellen), key=lambda g: SCHWEREGRAD_RANG[g])
    kopf = (
        "Kennwerte im Kopf: Prozessgruppe gesamt."
        if gruppe
        else f"Kennwerte im Kopf: {vertreter.kontext_kennung} (stärkste Abweichung)."
    )
    einzel = "\n".join(f"• {s.kontext_kennung}: {s.beobachtung}" for s in stellen)
    gesamt = f"• Prozessgruppe: {gruppe.beobachtung}\n" if gruppe else ""
    kandidaten = [*stellen, *([gruppe] if gruppe else [])]
    beginn = min((s.beginn for s in kandidaten), default=vertreter.beginn)
    ende = max((s.ende for s in kandidaten), default=vertreter.ende)
    return replace(
        vertreter,
        schweregrad=schweregrad,
        kontext_typ=Dimension.PROZESSGRUPPE,
        kontext_kennung=station,
        station=station,
        beginn=beginn,
        ende=ende,
        betroffene=tuple(s.kontext_kennung for s in stellen),
        beobachtung=(
            f"Gleichgerichtete Treffer an {len(stellen)} Schraubstellen der Station {station}, "
            f"zu einem Alarm gebündelt. {kopf}\n{gesamt}{einzel}"
        ),
        einflussfaktoren=EINFLUSSFAKTOREN[Dimension.PROZESSGRUPPE],
    )


def buendeln(treffer: Sequence[Treffer]) -> list[Treffer]:
    ergebnis: list[Treffer] = []
    je_station: dict[tuple[str, str, str, str, str], tuple[list[Treffer], list[Treffer]]] = {}
    for tr in treffer:
        if tr.kontext_typ in (Dimension.SCHRAUBSTELLE, Dimension.PROZESSGRUPPE) and tr.station:
            schluessel = (tr.fenster_id, tr.regel_id, tr.kennzahl, tr.richtung, tr.station)
            stellen, gruppen = je_station.setdefault(schluessel, ([], []))
            (stellen if tr.kontext_typ is Dimension.SCHRAUBSTELLE else gruppen).append(tr)
        else:
            ergebnis.append(tr)
    for stellen, gruppen in je_station.values():
        gruppe = gruppen[0] if gruppen else None
        if len(stellen) >= 2:
            ergebnis.append(_zusammenfassen(stellen, gruppe))
        elif stellen:
            ergebnis.append(stellen[0])
        elif gruppe:
            ergebnis.append(gruppe)
    return sorted(ergebnis, key=sortierschluessel)


def sortierschluessel(tr: Treffer) -> tuple[int, int, int, tuple[tuple[int, int | str], ...], str]:
    return (
        -SCHWEREGRAD_RANG[tr.schweregrad],
        _REGEL_REIHENFOLGE.get(tr.regel_id, 99),
        _DIMENSION_REIHENFOLGE[tr.kontext_typ],
        natuerlicher_schluessel(tr.kontext_kennung),
        tr.kennzahl,
    )


def regeln_ausfuehren(fenster: Analysefenster) -> list[Treffer]:
    if not fenster.zeilen:
        return []
    treffer = [tr for regel in REGELFUNKTIONEN for tr in regel(fenster)]
    return buendeln(treffer)
