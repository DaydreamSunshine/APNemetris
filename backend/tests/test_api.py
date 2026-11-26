from pathlib import Path

from fastapi.testclient import TestClient


def test_status(client: TestClient) -> None:
    antwort = client.get("/api/status")
    assert antwort.status_code == 200
    assert antwort.json()["datenbank_erreichbar"] is True


def test_importlaeufe_anfangs_leer(client: TestClient) -> None:
    assert client.get("/api/importlaeufe").json() == []


def test_eingang_wird_uebernommen(client: TestClient, eingang: Path) -> None:
    (eingang / "welle_1.csv").write_text("a;b\n1;2\n3;4\n\n", encoding="utf-8")

    ergebnis = client.post("/api/importlaeufe/eingang-verarbeiten").json()

    assert ergebnis["anzahl_bereits_bekannt"] == 0
    assert len(ergebnis["neu"]) == 1
    lauf = ergebnis["neu"][0]
    assert lauf["dateiname"] == "welle_1.csv"
    assert lauf["anzahl_zeilen"] == 2
    assert lauf["status"] == "registriert"
    assert lauf["importiert_am"].endswith(("Z", "+00:00"))


def test_gleicher_inhalt_wird_nicht_doppelt_uebernommen(client: TestClient, eingang: Path) -> None:
    (eingang / "welle_1.csv").write_text("a;b\n1;2\n", encoding="utf-8")
    client.post("/api/importlaeufe/eingang-verarbeiten")
    # Gleicher Inhalt unter neuem Namen zählt als bereits bekannt.
    (eingang / "welle_1_kopie.csv").write_text("a;b\n1;2\n", encoding="utf-8")

    ergebnis = client.post("/api/importlaeufe/eingang-verarbeiten").json()

    assert ergebnis["neu"] == []
    assert ergebnis["anzahl_bereits_bekannt"] == 2
    assert len(client.get("/api/importlaeufe").json()) == 1
