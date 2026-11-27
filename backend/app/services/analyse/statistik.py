"""Statistische Grundfunktionen, rein und ohne externe Bibliotheken.

Alle Funktionen sind deterministisch: gleiche Eingabe ⇒ gleiche Ausgabe.
Leere oder entartete Eingaben liefern `None` statt einer Ausnahme.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Testergebnis:
    z: float
    p_wert: float


def p_wert_normal(z: float) -> float:
    """Zweiseitiger p-Wert der Standardnormalverteilung."""
    return math.erfc(abs(z) / math.sqrt(2.0))


def z_fuer_alpha(alpha: float) -> float:
    """Zweiseitige Grenze |z| zum Signifikanzniveau alpha (Bisektion, deterministisch)."""
    unten, oben = 0.0, 40.0
    for _ in range(200):
        mitte = (unten + oben) / 2.0
        if p_wert_normal(mitte) > alpha:
            unten = mitte
        else:
            oben = mitte
    return oben


def zweiproportionen_test(x1: int, n1: int, x0: int, n0: int) -> Testergebnis | None:
    """Gepoolter zweiseitiger z-Test für p1 = x1/n1 gegen p0 = x0/n0."""
    if n1 <= 0 or n0 <= 0:
        return None
    p1 = x1 / n1
    p0 = x0 / n0
    gepoolt = (x1 + x0) / (n1 + n0)
    varianz = gepoolt * (1.0 - gepoolt) * (1.0 / n1 + 1.0 / n0)
    if varianz <= 0.0:
        return Testergebnis(0.0, 1.0)
    z = (p1 - p0) / math.sqrt(varianz)
    return Testergebnis(z, p_wert_normal(z))


def poisson_test(beobachtet: float, erwartet: float) -> Testergebnis | None:
    """Normalapproximation (O − E) / √E für Zählwerte."""
    if erwartet <= 0.0:
        return None
    z = (beobachtet - erwartet) / math.sqrt(erwartet)
    return Testergebnis(z, p_wert_normal(z))


def mittelwert(werte: Sequence[float]) -> float | None:
    return math.fsum(werte) / len(werte) if werte else None


def standardabweichung(werte: Sequence[float]) -> float | None:
    """Stichproben-Standardabweichung (n − 1)."""
    if len(werte) < 2:
        return None
    m = math.fsum(werte) / len(werte)
    return math.sqrt(math.fsum((w - m) ** 2 for w in werte) / (len(werte) - 1))


def quantil(sortiert: Sequence[float], q: float) -> float | None:
    """Quantil mit linearer Interpolation (Typ 7); erwartet aufsteigend sortierte Werte."""
    if not sortiert:
        return None
    position = (len(sortiert) - 1) * q
    unten = math.floor(position)
    oben = math.ceil(position)
    if unten == oben:
        return sortiert[unten]
    return sortiert[unten] + (sortiert[oben] - sortiert[unten]) * (position - unten)


def raenge(werte: Sequence[float]) -> list[float]:
    """Ränge 1…n, Bindungen erhalten den mittleren Rang."""
    reihenfolge = sorted(range(len(werte)), key=lambda i: (werte[i], i))
    ergebnis = [0.0] * len(werte)
    i = 0
    while i < len(reihenfolge):
        j = i
        while j + 1 < len(reihenfolge) and werte[reihenfolge[j + 1]] == werte[reihenfolge[i]]:
            j += 1
        mittlerer_rang = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ergebnis[reihenfolge[k]] = mittlerer_rang
        i = j + 1
    return ergebnis


def pearson(x: Sequence[float], y: Sequence[float]) -> float | None:
    n = len(x)
    if n < 3 or n != len(y):
        return None
    mx = math.fsum(x) / n
    my = math.fsum(y) / n
    sxy = math.fsum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    sxx = math.fsum((a - mx) ** 2 for a in x)
    syy = math.fsum((b - my) ** 2 for b in y)
    if sxx <= 0.0 or syy <= 0.0:
        return None
    return sxy / math.sqrt(sxx * syy)


def spearman(x: Sequence[float], y: Sequence[float]) -> float | None:
    if len(x) < 3 or len(x) != len(y):
        return None
    return pearson(raenge(x), raenge(y))


def mann_whitney(fenster: Sequence[float], basis: Sequence[float]) -> Testergebnis | None:
    """Mann-Whitney-U-Test (Normalapproximation mit Bindungskorrektur).

    Positives z: Werte im Fenster tendenziell größer als in der Basis.
    """
    n1, n2 = len(fenster), len(basis)
    if n1 == 0 or n2 == 0:
        return None
    alle = [*fenster, *basis]
    r = raenge(alle)
    rangsumme_1 = math.fsum(r[:n1])
    u1 = rangsumme_1 - n1 * (n1 + 1) / 2.0
    n = n1 + n2
    haeufigkeiten: dict[float, int] = {}
    for wert in alle:
        haeufigkeiten[wert] = haeufigkeiten.get(wert, 0) + 1
    bindungen = math.fsum(t**3 - t for t in haeufigkeiten.values() if t > 1)
    varianz = n1 * n2 / 12.0 * ((n + 1) - bindungen / (n * (n - 1))) if n > 1 else 0.0
    if varianz <= 0.0:
        return Testergebnis(0.0, 1.0)
    z = (u1 - n1 * n2 / 2.0) / math.sqrt(varianz)
    return Testergebnis(z, p_wert_normal(z))


@dataclass(frozen=True)
class Trendergebnis:
    z: float
    p_wert: float
    steigung: float  # Änderung des Anteils je Zeiteinheit (gewichtete kleinste Quadrate)


def cochran_armitage(
    zeitpunkte: Sequence[float], zaehler: Sequence[int], fallzahlen: Sequence[int]
) -> Trendergebnis | None:
    """Trendtest für Anteile über geordnete Zeitfenster (Scores = Zeitpunkte)."""
    gesamt_n = sum(fallzahlen)
    gesamt_x = sum(zaehler)
    if gesamt_n <= 0 or len(zeitpunkte) < 2:
        return None
    p = gesamt_x / gesamt_n
    t_mittel = math.fsum(t * n for t, n in zip(zeitpunkte, fallzahlen, strict=True)) / gesamt_n
    sxx = math.fsum(n * (t - t_mittel) ** 2 for t, n in zip(zeitpunkte, fallzahlen, strict=True))
    if sxx <= 0.0:
        return None
    statistik = math.fsum(
        t * (x - n * p) for t, x, n in zip(zeitpunkte, zaehler, fallzahlen, strict=True)
    )
    steigung = (
        math.fsum(
            (t - t_mittel) * (x - n * p)
            for t, x, n in zip(zeitpunkte, zaehler, fallzahlen, strict=True)
        )
        / sxx
    )
    varianz = p * (1.0 - p) * sxx
    if varianz <= 0.0:
        return Trendergebnis(0.0, 1.0, steigung)
    z = statistik / math.sqrt(varianz)
    return Trendergebnis(z, p_wert_normal(z), steigung)


def _gamma_reihe(a: float, x: float) -> float:
    summe = 1.0 / a
    term = summe
    nenner = a
    for _ in range(1000):
        nenner += 1.0
        term *= x / nenner
        summe += term
        if abs(term) < abs(summe) * 1e-15:
            break
    return summe * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _gamma_kettenbruch(a: float, x: float) -> float:
    winzig = 1e-300
    b = x + 1.0 - a
    c = 1.0 / winzig
    d = 1.0 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = winzig if abs(d) < winzig else d
        c = b + an / c
        c = winzig if abs(c) < winzig else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_p_wert(chi2: float, freiheitsgrade: int) -> float:
    """Obere Verteilungsfunktion der χ²-Verteilung (regularisierte Gammafunktion Q)."""
    if freiheitsgrade <= 0:
        return 1.0
    if chi2 <= 0.0:
        return 1.0
    a = freiheitsgrade / 2.0
    x = chi2 / 2.0
    if x < a + 1.0:
        return max(0.0, 1.0 - _gamma_reihe(a, x))
    return min(1.0, _gamma_kettenbruch(a, x))


@dataclass(frozen=True)
class Chi2Ergebnis:
    chi2: float
    freiheitsgrade: int
    p_wert: float
    cramers_v: float
    anteil_kleine_erwartung: float


def chi2_unabhaengigkeit(zaehler: Sequence[int], fallzahlen: Sequence[int]) -> Chi2Ergebnis | None:
    """χ²-Test für eine 2 × k-Tafel (Ereignis ja/nein je Gruppe)."""
    k = len(zaehler)
    gesamt_n = sum(fallzahlen)
    gesamt_x = sum(zaehler)
    if k < 2 or gesamt_n <= 0 or gesamt_x in (0, gesamt_n):
        return None
    p = gesamt_x / gesamt_n
    chi2 = 0.0
    klein = 0
    for x, n in zip(zaehler, fallzahlen, strict=True):
        for beobachtet, erwartet in ((x, n * p), (n - x, n * (1.0 - p))):
            if erwartet < 5.0:
                klein += 1
            if erwartet > 0.0:
                chi2 += (beobachtet - erwartet) ** 2 / erwartet
    df = k - 1
    return Chi2Ergebnis(
        chi2=chi2,
        freiheitsgrade=df,
        p_wert=chi2_p_wert(chi2, df),
        cramers_v=math.sqrt(chi2 / gesamt_n),
        anteil_kleine_erwartung=klein / (2 * k),
    )


def poisson_binomial(wahrscheinlichkeiten: Sequence[float]) -> list[float]:
    """Verteilung der Trefferzahl bei unabhängigen Versuchen mit verschiedenen p."""
    verteilung = [1.0]
    for p in wahrscheinlichkeiten:
        neu = [0.0] * (len(verteilung) + 1)
        for k, wert in enumerate(verteilung):
            neu[k] += wert * (1.0 - p)
            neu[k + 1] += wert * p
        verteilung = neu
    return verteilung
