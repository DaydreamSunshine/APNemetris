"""Vergleich Fenster gegen Vergleichsbasis: Delta, z-Test, Belastbarkeit, Schweregrad (rein)."""

from dataclasses import dataclass
from enum import StrEnum

from app.models.alarm import Schweregrad
from app.services.analyse import statistik
from app.services.analyse.regelwerk import PARAMETER, schweregrad_verschlechterung


class Veraenderung(StrEnum):
    HOEHER = "hoeher"
    NIEDRIGER = "niedriger"
    GLEICH = "gleich"


@dataclass(frozen=True)
class Anteilsvergleich:
    zaehler: int
    fallzahl: int
    wert: float | None
    referenz_zaehler: int
    referenz_fallzahl: int
    referenzwert: float | None
    differenz: float | None  # wert − referenzwert (Anteil, nicht Prozentpunkte)
    relative_differenz: float | None
    z_wert: float | None
    p_wert: float | None
    belastbar: bool
    veraenderung: Veraenderung
    schweregrad: Schweregrad


def anteile_vergleichen(
    x1: int,
    n1: int,
    x0: int,
    n0: int,
    *,
    hoeher_ist_schlechter: bool = True,
    vergleiche: int = 1,
) -> Anteilsvergleich:
    """Vergleich zweier Anteile; `vergleiche` > 1 aktiviert die Bonferroni-Korrektur."""
    wert = x1 / n1 if n1 else None
    referenzwert = x0 / n0 if n0 else None
    differenz = wert - referenzwert if wert is not None and referenzwert is not None else None
    relativ = differenz / referenzwert if differenz is not None and referenzwert else None
    test = statistik.zweiproportionen_test(x1, n1, x0, n0)

    belastbar = n1 >= PARAMETER.n_min and n0 >= PARAMETER.n_min
    if belastbar and x1 + x0 > 0:
        gepoolt = (x1 + x0) / (n1 + n0)
        kleinste = min(n1, n0) * min(gepoolt, 1.0 - gepoolt)
        belastbar = kleinste >= PARAMETER.min_erwartete_ereignisse or (x1 + x0) == (n1 + n0)

    if differenz is None or differenz == 0:
        veraenderung = Veraenderung.GLEICH
    else:
        veraenderung = Veraenderung.HOEHER if differenz > 0 else Veraenderung.NIEDRIGER

    if not belastbar or test is None:
        schweregrad = Schweregrad.UNBEKANNT
    elif x1 + x0 == 0:
        schweregrad = Schweregrad.NORMAL
    else:
        schweregrad = schweregrad_verschlechterung(
            test.z if hoeher_ist_schlechter else -test.z, vergleiche
        )

    return Anteilsvergleich(
        zaehler=x1,
        fallzahl=n1,
        wert=wert,
        referenz_zaehler=x0,
        referenz_fallzahl=n0,
        referenzwert=referenzwert,
        differenz=differenz,
        relative_differenz=relativ,
        z_wert=test.z if test else None,
        p_wert=test.p_wert if test else None,
        belastbar=belastbar,
        veraenderung=veraenderung,
        schweregrad=schweregrad,
    )
