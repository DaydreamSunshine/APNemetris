from pathlib import Path

from fastapi.testclient import TestClient

from app.konfiguration import Einstellungen, einstellungen_laden
from app.main import app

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


def upload_inhalt(*produkte: str, mit_bom: bool = True) -> bytes:
    text = csv_inhalt(*produkte)
    return (("\ufeff" if mit_bom else "") + text).encode("utf-8")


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


def test_upload_und_verarbeitung(client: TestClient, eingang: Path) -> None:
    antwort = client.post(
        "/api/importlaeufe/hochladen",
        files={"datei": ("welle_1.csv", upload_inhalt("P-1", "P-2"), "text/csv")},
    )

    assert antwort.status_code == 200
    assert antwort.json()["dateiname"] == "welle_1.csv"
    assert (eingang / "welle_1.csv").exists()

    ergebnis = client.post("/api/importlaeufe/eingang-verarbeiten").json()
    assert ergebnis["anzahl_bereits_bekannt"] == 0
    assert len(ergebnis["neu"]) == 1
    assert ergebnis["neu"][0]["dateiname"] == "welle_1.csv"
    assert ergebnis["neu"][0]["anzahl_zeilen"] == 2


def test_upload_ohne_bom_wird_abgelehnt(client: TestClient, eingang: Path) -> None:
    antwort = client.post(
        "/api/importlaeufe/hochladen",
        files={"datei": ("welle.csv", upload_inhalt("P-1", mit_bom=False), "text/csv")},
    )

    assert antwort.status_code == 400
    assert "BOM" in antwort.json()["detail"]
    assert list(eingang.glob("*.csv")) == []


def test_upload_falsche_endung_wird_abgelehnt(client: TestClient, eingang: Path) -> None:
    antwort = client.post(
        "/api/importlaeufe/hochladen",
        files={"datei": ("welle.txt", upload_inhalt("P-1"), "text/plain")},
    )

    assert antwort.status_code == 400
    assert "Dateiendung" in antwort.json()["detail"]
    assert list(eingang.glob("*.csv")) == []


def test_upload_falsche_spaltenanzahl_wird_abgelehnt(client: TestClient, eingang: Path) -> None:
    inhalt = "\ufeffspalte_a;spalte_b\n1;2\n".encode()

    antwort = client.post(
        "/api/importlaeufe/hochladen",
        files={"datei": ("welle.csv", inhalt, "text/csv")},
    )

    assert antwort.status_code == 400
    assert "Spaltenanzahl" in antwort.json()["detail"]
    assert list(eingang.glob("*.csv")) == []


def test_upload_ueberschreibt_keine_vorhandene_datei(client: TestClient, eingang: Path) -> None:
    (eingang / "welle.csv").write_text(csv_inhalt("P-ALT"), encoding="utf-8")

    antwort = client.post(
        "/api/importlaeufe/hochladen",
        files={"datei": ("welle.csv", upload_inhalt("P-NEU"), "text/csv")},
    )

    assert antwort.status_code == 200
    assert antwort.json()["dateiname"] == "welle_1.csv"
    assert (eingang / "welle.csv").read_text(encoding="utf-8") == csv_inhalt("P-ALT")


def test_upload_zu_gross_wird_abgelehnt(client: TestClient, eingang: Path) -> None:
    app.dependency_overrides[einstellungen_laden] = lambda: Einstellungen(
        datenbank_url="sqlite://", eingang_verzeichnis=eingang, max_upload_bytes=16
    )

    antwort = client.post(
        "/api/importlaeufe/hochladen",
        files={"datei": ("welle.csv", upload_inhalt("P-1"), "text/csv")},
    )

    assert antwort.status_code == 413
    assert "zu groß" in antwort.json()["detail"]
    assert list(eingang.glob("*.csv")) == []
