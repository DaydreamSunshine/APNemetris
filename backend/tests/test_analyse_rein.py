"""Unit-Tests der reinen Analysefunktionen (Statistik, Merkmale, Klassifikation)."""

import math
from dataclasses import replace
from datetime import datetime

import pytest

from app.models.alarm import Schweregrad
from app.services.analyse import statistik
from app.services.analyse.klassifikation import klassifiziere
from app.services.analyse.merkmale import Richtung, Rohvorgang, merkmale_bilden
from app.services.analyse.referenz import anteile_vergleichen
from app.services.analyse.regelwerk import Qualitaetsklasse, z_grenzen

BASIS = Rohvorgang(
    schraubfall_id=1,
    produkt_id=1,
    produkt_kennung="P-1",
    produktionszeitpunkt=datetime(2026, 9, 1, 8, 0),
    ingestion_batch="wave",
    variante="V",
    traeger="T",
    schraubstelle="A-FS-7",
    station="50",
    station_sps="050",
    konfiguration_id=1,
    beschreibung="x",
    sequenznummer=1,
    sps_status="I",
    versuchsanzahl=1,
    drehmoment_ist=12.0,
    drehmoment_status="00",
    winkel_ist=50.0,
    winkel_status="00",
    drehmoment_min=10.2,
    drehmoment_max=13.8,
    winkel_min=10.0,
    winkel_max=200.0,
    endergebnis_sps_status="I",
)


def klasse(**aenderungen: object) -> Qualitaetsklasse:
    return klassifiziere(merkmale_bilden(replace(BASIS, **aenderungen)))


@pytest.mark.parametrize(
    ("aenderungen", "erwartet"),
    [
        ({}, Qualitaetsklasse.OK),
        ({"winkel_ist": 999.99, "sps_status": "N"}, Qualitaetsklasse.NOK_UEBERLAUF),
        ({"drehmoment_ist": 99.99, "sps_status": "N"}, Qualitaetsklasse.NOK_UEBERLAUF),
        ({"drehmoment_ist": 0.0, "sps_status": "N"}, Qualitaetsklasse.NOK_UEBERLAUF),
        ({"drehmoment_ist": 5.0, "winkel_ist": 250.0}, Qualitaetsklasse.NOK_DURCHGEDREHT),
        ({"drehmoment_ist": 5.0}, Qualitaetsklasse.NOK_DREHMOMENT_UNTEN),
        ({"drehmoment_ist": 14.0}, Qualitaetsklasse.NOK_DREHMOMENT_OBEN),
        ({"winkel_ist": 9.5}, Qualitaetsklasse.WINKELGRENZE_OHNE_NOK),
        ({"winkel_ist": 9.5, "sps_status": "N"}, Qualitaetsklasse.NOK_WINKEL),
        ({"sps_status": "N"}, Qualitaetsklasse.NOK_OHNE_MESSGRUND),
        ({"versuchsanzahl": 2}, Qualitaetsklasse.NACHARBEIT_OHNE_MESSNOK),
        ({"sequenznummer": 3}, Qualitaetsklasse.DOPPELSEQUENZ),
    ],
)
def test_klassifikation(aenderungen: dict[str, object], erwartet: Qualitaetsklasse) -> None:
    assert klasse(**aenderungen) is erwartet


def test_99_99_im_band_ist_kein_ueberlauf() -> None:
    # An Stellen mit Band um 100 Nm ist 99,99 ein regulärer Messwert.
    m = merkmale_bilden(
        replace(BASIS, drehmoment_ist=99.99, drehmoment_min=85.0, drehmoment_max=115.0)
    )
    assert not m.ist_ueberlauf
    assert m.drehmoment_richtung is Richtung.INNERHALB


def test_merkmale_markieren_ohne_zu_entfernen() -> None:
    m = merkmale_bilden(replace(BASIS, winkel_ist=999.99))
    assert m.ist_ueberlauf_winkel and m.winkel_richtung is Richtung.UEBER
    assert m.drehmoment_abweichung == pytest.approx(1.8)


def test_zweiproportionen_test_bekannter_wert() -> None:
    # A-FS-8 Welle 1 gegen August (Second_Analysis.md): z ≈ +2,76.
    ergebnis = statistik.zweiproportionen_test(50, 1498, 58, 2926)
    assert ergebnis is not None
    assert ergebnis.z == pytest.approx(2.76, abs=0.01)


def test_z_grenzen_und_bonferroni() -> None:
    warnung, kritisch = z_grenzen()
    assert warnung == pytest.approx(1.96, abs=0.001)
    assert kritisch == pytest.approx(3.29, abs=0.001)
    assert z_grenzen(10)[0] > warnung


def test_chi2_p_wert() -> None:
    assert statistik.chi2_p_wert(3.841, 1) == pytest.approx(0.05, abs=1e-3)
    assert statistik.chi2_p_wert(18.307, 10) == pytest.approx(0.05, abs=1e-3)
    assert statistik.chi2_p_wert(0.0, 3) == 1.0


def test_korrelationen_und_raenge() -> None:
    assert statistik.pearson([1, 2, 3, 4], [2, 4, 6, 8]) == pytest.approx(1.0)
    assert statistik.spearman([1, 2, 3, 4], [10, 9, 1, 0]) == pytest.approx(-1.0)
    assert statistik.raenge([3.0, 1.0, 3.0]) == [2.5, 1.0, 2.5]


def test_mann_whitney_richtung() -> None:
    ergebnis = statistik.mann_whitney([5.0, 6.0, 7.0, 8.0] * 10, [1.0, 2.0, 3.0, 4.0] * 10)
    assert ergebnis is not None and ergebnis.z > 3


def test_cochran_armitage_erkennt_steigenden_trend() -> None:
    ergebnis = statistik.cochran_armitage([0, 1, 2, 3], [1, 5, 10, 20], [200, 200, 200, 200])
    assert ergebnis is not None
    assert ergebnis.z > 3 and ergebnis.steigung > 0


def test_poisson_binomial_summiert_auf_eins() -> None:
    verteilung = statistik.poisson_binomial([0.1, 0.2, 0.3])
    assert math.fsum(verteilung) == pytest.approx(1.0)
    assert verteilung[3] == pytest.approx(0.1 * 0.2 * 0.3)


def test_anteilsvergleich_mindestfallzahl() -> None:
    assert anteile_vergleichen(5, 50, 10, 1000).schweregrad is Schweregrad.UNBEKANNT
    keine = anteile_vergleichen(0, 500, 0, 500)
    assert keine.schweregrad is Schweregrad.NORMAL and keine.belastbar
    besser = anteile_vergleichen(0, 1000, 60, 1000, hoeher_ist_schlechter=True)
    assert besser.schweregrad is Schweregrad.INFORMATION
