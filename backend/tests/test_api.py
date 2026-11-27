from pathlib import Path

from fastapi.testclient import TestClient

KOPFZEILE = (
    "production_timestamp;ingestion_batch;product_id;product_variant;fixture_carrier;"
    "screw_point_id;position_number;sequence_number;station;station_plc;description;"
    "status;plc_status;attempt_count;torque_min_nm;torque_max_nm;torque_actual_nm;"
    "torque_status;angle_min_deg;angle_max_deg;angle_actual_deg;angle_status"
)


def zeile(
    produkt: str,
    *,
    batch: str = "wave_2026_09",
    stelle: str = "A-FS-1",
    status: str = "10",
) -> str:
    return (
        f"2026-09-01T08:00:00;{batch};{produkt};VARIANT-A;CARRIER-1;{stelle};1;1;60;070;"
        f"Verschraubung;{status};I;1;20,0;25,0;22,5;00;5,0;10,0;7,5;00"
    )


def csv_inhalt(*produkte: str) -> str:
    return "\n".join([KOPFZEILE, *(zeile(p) for p in produkte)]) + "\n"


def test_status(client: TestClient) -> None:
    antwort = client.get("/api/status")
    assert antwort.status_code == 200
    assert antwort.json()["datenbank_erreichbar"] is True


def test_importlaeufe_anfangs_leer(client: TestClient) -> None:
    assert client.get("/api/importlaeufe").json() == []


def test_eingang_wird_uebernommen(client: TestClient, eingang: Path) -> None:
    (eingang / "welle_1.csv").write_text(csv_inhalt("P-1", "P-2"), encoding="utf-8")

    ergebnis = client.post("/api/importlaeufe/eingang-verarbeiten").json()

    assert ergebnis["anzahl_bereits_bekannt"] == 0
    assert len(ergebnis["neu"]) == 1
    lauf = ergebnis["neu"][0]
    assert lauf["dateiname"] == "welle_1.csv"
    assert lauf["anzahl_zeilen"] == 2
    assert lauf["status"] == "importiert"
    assert lauf["importiert_am"].endswith(("Z", "+00:00"))


def test_gleicher_inhalt_wird_nicht_doppelt_uebernommen(client: TestClient, eingang: Path) -> None:
    (eingang / "welle_1.csv").write_text(csv_inhalt("P-1"), encoding="utf-8")
    client.post("/api/importlaeufe/eingang-verarbeiten")
    # Gleicher Inhalt unter neuem Namen zählt als bereits bekannt.
    (eingang / "welle_1_kopie.csv").write_text(csv_inhalt("P-1"), encoding="utf-8")

    ergebnis = client.post("/api/importlaeufe/eingang-verarbeiten").json()

    assert ergebnis["neu"] == []
    assert ergebnis["anzahl_bereits_bekannt"] == 2
    assert len(client.get("/api/importlaeufe").json()) == 1


def test_neue_welle_wird_inkrementell_ergaenzt(client: TestClient, eingang: Path) -> None:
    (eingang / "welle_1.csv").write_text(csv_inhalt("P-1"), encoding="utf-8")
    (eingang / "welle_2.csv").write_text(csv_inhalt("P-1", "P-2"), encoding="utf-8")

    ergebnis = client.post("/api/importlaeufe/eingang-verarbeiten").json()

    # Beide Wellen werden als eigener Importlauf übernommen; keine überschreibt die andere.
    assert ergebnis["anzahl_bereits_bekannt"] == 0
    assert len(ergebnis["neu"]) == 2
    assert len(client.get("/api/importlaeufe").json()) == 2
