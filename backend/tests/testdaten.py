"""Deterministische Test-CSV mit bekannten Kennzahlen (Golden-Daten).

Zwei Lieferungen, drei Schraubstellen (S-1, S-2 an Station 10; S-3 an Station 20):

- historical_2026_08: 300 Produkte, 03.–30.08.; NOK an S-1 bei jedem 20. Produkt (15),
  an S-2 bei jedem 50. (6), an S-3 genau ein Überlauf (Winkel 999,99) bei Produkt 7.
- wave_01_2026_09_01_14: 200 Produkte, 01.–14.09.; NOK an S-1 bei jedem 100. (2),
  an S-2 bei jedem 10. (20) → S-2 verschlechtert sich deutlich.
"""

from datetime import datetime, timedelta

KOPFZEILE = (
    "production_timestamp;ingestion_batch;product_id;product_variant;fixture_carrier;"
    "screw_point_id;position_number;sequence_number;station;station_plc;description;"
    "status;plc_status;attempt_count;torque_min_nm;torque_max_nm;torque_actual_nm;"
    "torque_status;angle_min_deg;angle_max_deg;angle_actual_deg;angle_status"
)

STELLEN = (("S-1", "10", 1), ("S-2", "10", 2), ("S-3", "20", 3))
HISTORISCH = "historical_2026_08"
WELLE = "wave_01_2026_09_01_14"


def _zahl(wert: float) -> str:
    return f"{wert:.2f}".replace(".", ",")


def _zeile(
    zeit: datetime,
    batch: str,
    produkt: str,
    stelle: str,
    station: str,
    position: int,
    *,
    status: str,
    sps: str,
    versuche: int,
    drehmoment: float,
    winkel: float,
    variante: str,
    traeger: str,
) -> str:
    dm_status = "00" if 20.0 <= drehmoment <= 25.0 else "01"
    w_status = "00" if 10.0 <= winkel <= 100.0 else "01"
    sequenz = 1 if status == "10" else 2
    return (
        f"{zeit.isoformat()};{batch};{produkt};{variante};{traeger};{stelle};{position};"
        f"{sequenz};{station};0{station};Verschraubung {stelle};{status};{sps};{versuche};"
        f"20,00;25,00;{_zahl(drehmoment)};{dm_status};10,00;100,00;{_zahl(winkel)};{w_status}"
    )


def lieferung(
    batch: str,
    beginn: datetime,
    tage: int,
    anzahl: int,
    erste_nummer: int,
    nok_teiler: dict[str, int],
    ueberlauf: tuple[int, str] | None = None,
) -> str:
    zeilen = [KOPFZEILE]
    for i in range(anzahl):
        zeit = beginn + timedelta(minutes=i * tage * 24 * 60 // anzahl)
        produkt = f"P-{erste_nummer + i:05d}"
        variante = f"V-{i % 3}"
        traeger = f"T-{i % 5}"
        for stelle, station, position in STELLEN:
            # Gleichmäßiger Winkelverlauf um 50°, damit Verteilungen stabil sind.
            winkel = 40.0 + (i * 7 + position) % 20
            drehmoment = 21.0 + ((i + position) % 30) / 10
            teiler = nok_teiler.get(stelle)
            ist_ueberlauf = ueberlauf is not None and ueberlauf == (i, stelle)
            ist_nok = ist_ueberlauf or (teiler is not None and i % teiler == 0)
            gemeinsam = {"variante": variante, "traeger": traeger}
            if ist_nok:
                erst_winkel = 999.99 if ist_ueberlauf else 120.0
                zeilen.append(
                    _zeile(
                        zeit,
                        batch,
                        produkt,
                        stelle,
                        station,
                        position,
                        status="10",
                        sps="N",
                        versuche=2,
                        drehmoment=15.0,
                        winkel=erst_winkel,
                        **gemeinsam,
                    )
                )
                zeilen.append(
                    _zeile(
                        zeit,
                        batch,
                        produkt,
                        stelle,
                        station,
                        position,
                        status="00",
                        sps="I",
                        versuche=2,
                        drehmoment=drehmoment,
                        winkel=winkel,
                        **gemeinsam,
                    )
                )
            else:
                for status in ("10", "00"):
                    zeilen.append(
                        _zeile(
                            zeit,
                            batch,
                            produkt,
                            stelle,
                            station,
                            position,
                            status=status,
                            sps="I",
                            versuche=1,
                            drehmoment=drehmoment,
                            winkel=winkel,
                            **gemeinsam,
                        )
                    )
    return "\n".join(zeilen) + "\n"


def historische_lieferung() -> str:
    return lieferung(
        HISTORISCH,
        datetime(2026, 8, 3, 6, 0),
        27,
        300,
        1,
        {"S-1": 20, "S-2": 50},
        ueberlauf=(7, "S-3"),
    )


def welle_1() -> str:
    return lieferung(WELLE, datetime(2026, 9, 1, 6, 0), 13, 200, 301, {"S-1": 100, "S-2": 10})
