"""Golden-Tests der Analyse-Endpunkte gegen feste Testdaten (tests/testdaten.py)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.testdaten import HISTORISCH, WELLE, historische_lieferung, welle_1


@pytest.fixture
def mit_daten(client: TestClient, eingang: Path) -> TestClient:
    (eingang / "a_historisch.csv").write_text(historische_lieferung(), encoding="utf-8-sig")
    (eingang / "b_welle_1.csv").write_text(welle_1(), encoding="utf-8-sig")
    ergebnis = client.post("/api/importlaeufe/eingang-verarbeiten").json()
    assert len(ergebnis["neu"]) == 2
    assert ergebnis["alarme"]["neu"] > 0
    return client


def kennzahl(antwort: dict, name: str) -> dict:
    return next(k for k in antwort["kennzahlen"] if k["kennzahl"] == name)


def gruppe(antwort: dict, kennung: str) -> dict:
    return next(g for g in antwort["gruppen"] if g["kennung"] == kennung)


def test_leere_datenbank_liefert_leerantworten(client: TestClient) -> None:
    antwort = client.get("/api/kennzahlen").json()
    assert antwort["kontext"]["fallzahl"] == 0
    assert kennzahl(antwort, "nok_rate")["wert"] is None
    assert client.get("/api/schraubstellen").json()["gruppen"] == []
    assert client.get("/api/auffaelligkeiten").json()["auffaelligkeiten"] == []
    assert client.get("/api/alarme").json() == []


def test_kennzahlen_gesamt(mit_daten: TestClient) -> None:
    antwort = mit_daten.get("/api/kennzahlen").json()
    nok = kennzahl(antwort, "nok_rate")
    assert nok["fallzahl"] == 1500
    assert nok["zaehler"] == 44
    assert nok["wert"] == pytest.approx(44 / 1500, abs=1e-6)
    assert nok["referenzwert"] == nok["wert"]  # Basis gesamt = Fenster
    assert kennzahl(antwort, "fttq")["zaehler"] == 1500 - 44
    assert antwort["kontext"]["regelwerk_version"]
    assert antwort["kontext"]["zeitraum"]["von"].startswith("2026-08-03")
    modi = {m["klasse"]: m["anzahl"] for m in antwort["modi"]}
    assert modi["NOK_UEBERLAUF"] == 1
    assert modi["NOK_DURCHGEDREHT"] == 43


def test_welle_gegen_vorher(mit_daten: TestClient) -> None:
    antwort = mit_daten.get(
        "/api/schraubstellen", params={"batch": WELLE, "basis": "vorher"}
    ).json()
    s2 = gruppe(antwort, "S-2")
    assert s2["nok_rate"]["wert"] == pytest.approx(0.1)
    assert s2["nok_rate"]["referenzwert"] == pytest.approx(0.02)
    assert s2["nok_rate"]["schweregrad"] == "Kritisch"
    assert s2["status"] == "Kritisch"
    s1 = gruppe(antwort, "S-1")
    assert s1["nok_rate"]["schweregrad"] == "Information"  # 1 % statt 5 %
    assert s1["winkel"]["anzahl"] == 200


def test_auffaelligkeiten_deterministisch(mit_daten: TestClient) -> None:
    parameter = {"batch": WELLE, "basis": "vorher"}
    erste = mit_daten.get("/api/auffaelligkeiten", params=parameter).json()
    zweite = mit_daten.get("/api/auffaelligkeiten", params=parameter).json()
    assert erste == zweite
    referenz = [
        a
        for a in erste["auffaelligkeiten"]
        if a["regel_id"] == "R-REFERENZ" and a["kontext_kennung"] == "S-2"
    ]
    assert len(referenz) == 1
    assert referenz[0]["schweregrad"] == "Kritisch"
    assert referenz[0]["beobachtung"] and referenz[0]["interpretation"]

    detail = mit_daten.get(f"/api/auffaelligkeiten/{referenz[0]['id']}", params=parameter)
    assert detail.status_code == 200
    assert mit_daten.get("/api/auffaelligkeiten/unbekannt", params=parameter).status_code == 404


def test_verlauf_mit_prozesswerten(mit_daten: TestClient) -> None:
    antwort = mit_daten.get(
        "/api/verlauf", params={"schraubstelle": "S-1", "intervall": "woche"}
    ).json()
    assert len(antwort["punkte"]) >= 6
    assert sum(p["fallzahl"] for p in antwort["punkte"]) == 500
    assert antwort["punkte"][0]["winkel"]["median"] is not None
    assert len(antwort["grenzwerte"]) == 1
    ohne_stelle = mit_daten.get("/api/verlauf").json()
    assert ohne_stelle["punkte"][0]["winkel"] is None


def test_gruppenendpunkte(mit_daten: TestClient) -> None:
    prozessgruppen = mit_daten.get("/api/prozessgruppen").json()
    assert [g["kennung"] for g in prozessgruppen["gruppen"]] == ["10", "20"]
    assert gruppe(prozessgruppen, "10")["bezeichnung"] == "S-1, S-2"
    assert len(mit_daten.get("/api/varianten").json()["gruppen"]) == 3
    assert len(mit_daten.get("/api/werkstuecktraeger").json()["gruppen"]) == 5


def test_korrelationskatalog(mit_daten: TestClient) -> None:
    antwort = mit_daten.get("/api/korrelationen").json()
    assert [k["katalog_id"] for k in antwort["korrelationen"]] == [
        "K1",
        "K2",
        "K3",
        "K4",
        "K5",
        "K6",
    ]
    assert "Kausalität" in antwort["hinweis_kausalitaet"]
    k3 = antwort["korrelationen"][2]
    assert k3["freiheitsgrade"] == 2 and k3["p_wert"] < 0.05
    assert mit_daten.get("/api/korrelationen", params={"katalog_id": "K9"}).status_code == 404


def test_schraubfaelle_drilldown(mit_daten: TestClient) -> None:
    antwort = mit_daten.get("/api/schraubfaelle", params={"klasse": "NOK_UEBERLAUF"}).json()
    assert antwort["gesamt"] == 1
    eintrag = antwort["eintraege"][0]
    assert eintrag["winkel_ist"] == pytest.approx(999.99)
    assert eintrag["ist_ueberlauf"] is True
    seite = mit_daten.get("/api/schraubfaelle", params={"seitengroesse": 10, "seite": 2}).json()
    assert seite["gesamt"] == 1500 and len(seite["eintraege"]) == 10


def test_datenstand_regelwerk_auswahl(mit_daten: TestClient) -> None:
    datenstand = mit_daten.get("/api/datenstand").json()
    assert [b["ingestion_batch"] for b in datenstand["batches"]] == [HISTORISCH, WELLE]
    assert datenstand["batches"][0]["ist_historisch"] is True
    assert datenstand["anzahl_schraubfaelle"] == 1500
    assert mit_daten.get("/api/regelwerk").json()["version"] == datenstand["regelwerk_version"]
    auswahl = mit_daten.get("/api/auswahlwerte").json()
    assert auswahl["schraubstellen"] == ["S-1", "S-2", "S-3"]
    assert auswahl["batches"] == [HISTORISCH, WELLE]


def test_alarme_persistent_und_dedupliziert(mit_daten: TestClient) -> None:
    alarme = mit_daten.get("/api/alarme").json()
    assert alarme
    s2 = [
        a
        for a in alarme
        if a["regel_id"] == "R-REFERENZ" and a["kontext_bezeichnung"] == "Schraubstelle S-2"
    ]
    assert len(s2) == 1 and s2[0]["fenster"] == WELLE and s2[0]["status"] == "offen"
    assert s2[0]["referenzwert"] == pytest.approx(0.02)

    erneut = mit_daten.post("/api/alarme/auswerten").json()
    assert erneut["neu"] == 0
    assert erneut["unveraendert"] == len(alarme)
    assert len(mit_daten.get("/api/alarme").json()) == len(alarme)

    geaendert = mit_daten.patch(f"/api/alarme/{s2[0]['id']}", json={"status": "erledigt"})
    assert geaendert.json()["status"] == "erledigt"
    mit_daten.post("/api/alarme/auswerten")
    assert mit_daten.get(f"/api/alarme/{s2[0]['id']}").json()["status"] == "erledigt"
    assert mit_daten.get("/api/alarme/99999").status_code == 404
    gefiltert = mit_daten.get("/api/alarme", params={"status": "erledigt"}).json()
    assert [a["id"] for a in gefiltert] == [s2[0]["id"]]
