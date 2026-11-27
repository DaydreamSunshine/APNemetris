"""Stufe 4b: geschlossener Korrelationskatalog K1–K6 (rein, keine freie Korrelationssuche)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from app.services.analyse import statistik
from app.services.analyse import texte as t
from app.services.analyse.auffaelligkeiten import clusteranalyse
from app.services.analyse.datensatz import Analysezeile, Dimension, gruppieren
from app.services.analyse.kennzahlen import (
    Intervall,
    Kennzahl,
    drehmomentwerte,
    winkelwerte,
    zaehlen,
    zeitfenster,
)
from app.services.analyse.regelwerk import (
    HINWEIS_KAUSALITAET,
    KORRELATIONEN,
    PARAMETER,
    runden_wert,
)

Zelle = str | float | int | None


@dataclass(frozen=True)
class Tabelle:
    spalten: tuple[str, ...]
    zeilen: list[tuple[Zelle, ...]]


@dataclass(frozen=True)
class Korrelationsergebnis:
    katalog_id: str
    koeffizient: float | None
    koeffizient_art: str
    pruefgroesse: float | None
    p_wert: float | None
    freiheitsgrade: int | None
    fallzahl: int
    aussage: str
    hinweise: list[str] = field(default_factory=list)
    tabelle: Tabelle | None = None

    @property
    def definition(self) -> tuple[str, str, str]:
        d = next(k for k in KORRELATIONEN if k.id == self.katalog_id)
        return d.titel, d.verfahren, d.guardrail


def _r(wert: float | None) -> float | None:
    return runden_wert(wert)


def k1_drehmoment_winkel(zeilen: Sequence[Analysezeile]) -> Korrelationsergebnis:
    gueltig = [z for z in zeilen if not z.merkmale.ist_ueberlauf]
    tabelle: list[tuple[Zelle, ...]] = []
    je_stelle: list[float] = []
    for kennung, gruppe in gruppieren(gueltig, Dimension.SCHRAUBSTELLE).items():
        x = [z.roh.drehmoment_ist for z in gruppe]
        y = [z.roh.winkel_ist for z in gruppe]
        r = statistik.pearson(x, y)
        rho = statistik.spearman(x, y)
        if r is not None:
            je_stelle.append(r)
        tabelle.append((kennung, len(gruppe), _r(r), _r(rho)))
    global_r = statistik.pearson(
        [z.roh.drehmoment_ist for z in gueltig], [z.roh.winkel_ist for z in gueltig]
    )
    tabelle.append(("Gesamt (nur Vergleich)", len(gueltig), _r(global_r), None))
    median = statistik.quantil(sorted(je_stelle), 0.5)
    hinweise = [
        "Überlaufcodes sind ausgeschlossen.",
        "Nie über Schraubstellen mitteln: Die Stellen haben unterschiedliche Grenzwerte.",
    ]
    if global_r is not None and median is not None and (global_r > 0) != (median > 0):
        hinweise.append(
            "Simpson-Paradox: Die globale Korrelation hat ein anderes Vorzeichen als die "
            "Korrelation innerhalb der Stellen; sie entsteht durch die Unterschiede zwischen "
            "den Stellen."
        )
    return Korrelationsergebnis(
        katalog_id="K1",
        koeffizient=_r(median),
        koeffizient_art="Median Pearson r je Schraubstelle",
        pruefgroesse=None,
        p_wert=None,
        freiheitsgrade=None,
        fallzahl=len(gueltig),
        aussage=(
            f"Innerhalb der Schraubstellen liegt Pearson r im Median bei {t.zahl(median)} "
            f"(Spanne {t.zahl(min(je_stelle, default=None))} bis "
            f"{t.zahl(max(je_stelle, default=None))}); global über alle Stellen "
            f"r = {t.zahl(global_r)}."
        ),
        hinweise=[*hinweise, HINWEIS_KAUSALITAET],
        tabelle=Tabelle(("Schraubstelle", "n", "Pearson r", "Spearman ρ"), tabelle),
    )


def _trend(zeilen: Sequence[Analysezeile]) -> tuple[int, statistik.Trendergebnis | None]:
    wochen = zeitfenster(zeilen, Intervall.WOCHE)
    if len(wochen) < PARAMETER.trend_min_fenster:
        return len(wochen), None
    erste = next(iter(wochen))
    zaehlungen = [zaehlen(w) for w in wochen.values()]
    return len(wochen), statistik.cochran_armitage(
        [(b - erste).days / 7 for b in wochen],
        [z.nok for z in zaehlungen],
        [z.fallzahl for z in zaehlungen],
    )


def k2_nok_zeit(zeilen: Sequence[Analysezeile]) -> Korrelationsergebnis:
    anzahl_wochen, gesamt = _trend(zeilen)
    tabelle: list[tuple[Zelle, ...]] = []
    for kennung, gruppe in gruppieren(zeilen, Dimension.SCHRAUBSTELLE).items():
        wochen, ergebnis = _trend(gruppe)
        tabelle.append(
            (
                kennung,
                wochen,
                _r(ergebnis.steigung * 100) if ergebnis else None,
                _r(ergebnis.z) if ergebnis else None,
                _r(ergebnis.p_wert) if ergebnis else None,
            )
        )
    if gesamt is None:
        aussage = (
            f"Zu wenige Kalenderwochen ({anzahl_wochen}; mindestens "
            f"{PARAMETER.trend_min_fenster}) für eine Trendaussage."
        )
    else:
        aussage = (
            f"NOK-Rate über {anzahl_wochen} Kalenderwochen: Steigung "
            f"{t.prozentpunkte(gesamt.steigung)} je Woche, z = {t.zahl(gesamt.z)}, "
            f"p = {t.zahl(gesamt.p_wert, 4)}."
        )
    return Korrelationsergebnis(
        katalog_id="K2",
        koeffizient=_r(gesamt.steigung) if gesamt else None,
        koeffizient_art="Steigung NOK-Rate je Woche (Anteil)",
        pruefgroesse=_r(gesamt.z) if gesamt else None,
        p_wert=_r(gesamt.p_wert) if gesamt else None,
        freiheitsgrade=None,
        fallzahl=len(zeilen),
        aussage=aussage,
        hinweise=[
            "Wochen ohne Produktion fehlen und gelten nicht als Ausfall.",
            HINWEIS_KAUSALITAET,
        ],
        tabelle=Tabelle(
            ("Schraubstelle", "Wochen", "Steigung (pp/Woche)", "z", "p"),
            tabelle,
        ),
    )


def _chi2_dimension(
    katalog_id: str,
    zeilen: Sequence[Analysezeile],
    dimension: Dimension,
    name: str,
    spalte: str,
) -> Korrelationsergebnis:
    gruppen = [
        (kennung, zaehlen(g))
        for kennung, g in gruppieren(zeilen, dimension).items()
        if len(g) >= PARAMETER.n_min
    ]
    ausgeschlossen = len(gruppieren(zeilen, dimension)) - len(gruppen)
    ergebnis = statistik.chi2_unabhaengigkeit(
        [z.nok for _, z in gruppen], [z.fallzahl for _, z in gruppen]
    )
    gesamt_n = sum(z.fallzahl for _, z in gruppen)
    gesamt_x = sum(z.nok for _, z in gruppen)
    p = gesamt_x / gesamt_n if gesamt_n else 0.0
    tabelle: list[tuple[Zelle, ...]] = []
    for kennung, z in sorted(gruppen, key=lambda e: -(e[1].nok - e[1].fallzahl * p)):
        erwartet = z.fallzahl * p
        residuum = (z.nok - erwartet) / erwartet**0.5 if erwartet > 0 else None
        tabelle.append(
            (
                kennung,
                z.fallzahl,
                z.nok,
                _r(z.anteil(Kennzahl.NOK_RATE)),
                _r(erwartet),
                _r(residuum),
            )
        )
    hinweise = [f"Nur {name} mit mindestens {PARAMETER.n_min} Erstversuchen."]
    if ausgeschlossen:
        hinweise.append(f"{ausgeschlossen} {name} wegen zu kleiner Fallzahl ausgeschlossen.")
    if ergebnis is not None and ergebnis.anteil_kleine_erwartung > 0.2:
        hinweise.append(
            f"{t.prozent(ergebnis.anteil_kleine_erwartung, 0)} der Zellen haben eine Erwartung "
            "unter 5; die χ²-Näherung ist dann nur eingeschränkt belastbar."
        )
    if ergebnis is None:
        aussage = "Kein Test möglich (zu wenige Gruppen oder keine NOK im Fenster)."
    else:
        aussage = (
            f"χ² = {t.zahl(ergebnis.chi2)} bei {ergebnis.freiheitsgrade} Freiheitsgraden, "
            f"p = {t.zahl(ergebnis.p_wert, 4)}, Cramérs V = {t.zahl(ergebnis.cramers_v, 3)}. "
            "Residuum > 2: deutlich mehr NOK als bei Unabhängigkeit erwartet."
        )
    return Korrelationsergebnis(
        katalog_id=katalog_id,
        koeffizient=_r(ergebnis.cramers_v) if ergebnis else None,
        koeffizient_art="Cramérs V",
        pruefgroesse=_r(ergebnis.chi2) if ergebnis else None,
        p_wert=_r(ergebnis.p_wert) if ergebnis else None,
        freiheitsgrade=ergebnis.freiheitsgrade if ergebnis else None,
        fallzahl=gesamt_n,
        aussage=aussage,
        hinweise=[*hinweise, HINWEIS_KAUSALITAET],
        tabelle=Tabelle(
            (spalte, "n", "NOK", "NOK-Rate", "erwartet", "Residuum"),
            tabelle,
        ),
    )


def k3_nok_stelle(zeilen: Sequence[Analysezeile]) -> Korrelationsergebnis:
    return _chi2_dimension("K3", zeilen, Dimension.SCHRAUBSTELLE, "Schraubstellen", "Schraubstelle")


def k4_nok_traeger(zeilen: Sequence[Analysezeile]) -> Korrelationsergebnis:
    return _chi2_dimension(
        "K4", zeilen, Dimension.WERKSTUECKTRAEGER, "Werkstückträger", "Werkstückträger"
    )


def k5_cluster(zeilen: Sequence[Analysezeile]) -> Korrelationsergebnis:
    analyse = clusteranalyse(zeilen)
    if analyse is None:
        return Korrelationsergebnis(
            "K5",
            None,
            "Faktor beobachtet/erwartet",
            None,
            None,
            None,
            0,
            "Keine Daten im Fenster.",
            [HINWEIS_KAUSALITAET],
        )
    test = statistik.poisson_test(analyse.beobachtet_ab_schwelle, analyse.erwartet_ab_schwelle)
    faktor = (
        analyse.beobachtet_ab_schwelle / analyse.erwartet_ab_schwelle
        if analyse.erwartet_ab_schwelle > 0
        else None
    )
    schluessel = sorted(set(analyse.beobachtet) | set(analyse.erwartet))
    tabelle: list[tuple[Zelle, ...]] = [
        (k, analyse.beobachtet.get(k, 0), _r(analyse.erwartet.get(k, 0.0))) for k in schluessel
    ]
    schwelle = PARAMETER.cluster_min_nok_je_produkt
    dispersion = (
        analyse.beobachtete_varianz / analyse.erwartete_varianz
        if analyse.erwartete_varianz > 0
        else None
    )
    return Korrelationsergebnis(
        katalog_id="K5",
        koeffizient=_r(faktor),
        koeffizient_art=f"Faktor beobachtet/erwartet (Produkte mit ≥ {schwelle} NOK)",
        pruefgroesse=_r(test.z) if test else None,
        p_wert=_r(test.p_wert) if test else None,
        freiheitsgrade=None,
        fallzahl=analyse.produkte,
        aussage=(
            f"{t.ganzzahl(analyse.beobachtet_ab_schwelle)} Produkte mit ≥ {schwelle} NOK "
            f"beobachtet, {t.zahl(analyse.erwartet_ab_schwelle, 1)} bei Unabhängigkeit erwartet "
            f"(Faktor {t.zahl(faktor, 1)}); Dispersionsverhältnis {t.zahl(dispersion)}."
        ),
        hinweise=[
            "Erwartung aus den NOK-Raten der Schraubstellen im Fenster (Poisson-Binomial).",
            HINWEIS_KAUSALITAET,
        ],
        tabelle=Tabelle(("NOK je Produkt", "Produkte beobachtet", "Produkte erwartet"), tabelle),
    )


def k6_drift(zeilen: Sequence[Analysezeile]) -> Korrelationsergebnis:
    messgroessen: tuple[
        tuple[str, str, Callable[[Sequence[Analysezeile]], tuple[list[float], int]]], ...
    ] = (("Winkel", "°", winkelwerte), ("Drehmoment", "Nm", drehmomentwerte))
    tabelle: list[tuple[Zelle, ...]] = []
    staerkste: tuple[float, str] | None = None
    for kennung, gruppe in gruppieren(zeilen, Dimension.SCHRAUBSTELLE).items():
        wochen = zeitfenster(gruppe, Intervall.WOCHE)
        for name, einheit, werte_von in messgroessen:
            mediane: list[float] = []
            for w in wochen.values():
                werte, _ = werte_von(w)
                median = statistik.quantil(sorted(werte), 0.5)
                if median is not None:
                    mediane.append(median)
            if len(mediane) < PARAMETER.trend_min_fenster:
                tabelle.append((kennung, f"{name} ({einheit})", len(mediane), None, None, None))
                continue
            rho = statistik.spearman(list(range(len(mediane))), mediane)
            tabelle.append(
                (
                    kennung,
                    f"{name} ({einheit})",
                    len(mediane),
                    _r(mediane[0]),
                    _r(mediane[-1]),
                    _r(rho),
                )
            )
            if rho is not None and (staerkste is None or abs(rho) > abs(staerkste[0])):
                staerkste = (rho, f"{kennung} {name}")
    aussage = (
        f"Stärkster monotoner Verlauf der Wochenmediane: {staerkste[1]} (Spearman ρ = "
        f"{t.zahl(staerkste[0])})."
        if staerkste
        else f"Zu wenige Kalenderwochen (mindestens {PARAMETER.trend_min_fenster})."
    )
    return Korrelationsergebnis(
        katalog_id="K6",
        koeffizient=_r(staerkste[0]) if staerkste else None,
        koeffizient_art="Spearman ρ Wochenindex ↔ Wochenmedian (stärkster Verlauf)",
        pruefgroesse=None,
        p_wert=None,
        freiheitsgrade=None,
        fallzahl=len(zeilen),
        aussage=aussage,
        hinweise=["Überlaufcodes ausgeschlossen; Median je Kalenderwoche.", HINWEIS_KAUSALITAET],
        tabelle=Tabelle(
            (
                "Schraubstelle",
                "Messgröße",
                "Wochen",
                "Median erste Woche",
                "Median letzte Woche",
                "Spearman ρ",
            ),
            tabelle,
        ),
    )


KATALOG: dict[str, Callable[[Sequence[Analysezeile]], Korrelationsergebnis]] = {
    "K1": k1_drehmoment_winkel,
    "K2": k2_nok_zeit,
    "K3": k3_nok_stelle,
    "K4": k4_nok_traeger,
    "K5": k5_cluster,
    "K6": k6_drift,
}
