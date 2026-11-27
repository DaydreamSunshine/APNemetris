from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.basis import Basis, UtcZeitpunkt, jetzt_utc


class ImportStatus(StrEnum):
    REGISTRIERT = "registriert"  # Datei bekannt, Zeilen noch nicht übernommen
    IMPORTIERT = "importiert"
    FEHLERHAFT = "fehlerhaft"


class Verarbeitung(StrEnum):
    """Was mit einer gelieferten Zeile geschehen ist."""

    NEU = "neu"  # als Schraubvorgang übernommen
    DUPLIKAT = "duplikat"  # Schlüssel existierte bereits; verweist auf den vorhandenen Vorgang
    FEHLER = "fehler"  # Format/Typ ungültig; nur als Rohzeile gespeichert


class Importlauf(Basis):
    """Eine übernommene Datenlieferung ("Datenwelle")."""

    __tablename__ = "importlaeufe"

    id: Mapped[int] = mapped_column(primary_key=True)
    dateiname: Mapped[str] = mapped_column(String(255))
    # SHA-256 des Dateiinhalts: dieselbe Lieferung wird nie doppelt übernommen.
    pruefsumme: Mapped[str] = mapped_column(String(64), unique=True)
    importiert_am: Mapped[datetime] = mapped_column(UtcZeitpunkt(), default=jetzt_utc)
    anzahl_zeilen: Mapped[int]
    status: Mapped[str] = mapped_column(String(32), default=ImportStatus.REGISTRIERT.value)
    # Werte aus der Spalte `ingestion_batch`, kommagetrennt, falls mehrere geliefert wurden.
    ingestion_batch: Mapped[str | None] = mapped_column(String(255))
    anzahl_neu: Mapped[int] = mapped_column(default=0, server_default="0")
    anzahl_duplikate: Mapped[int] = mapped_column(default=0, server_default="0")
    anzahl_fehler: Mapped[int] = mapped_column(default=0, server_default="0")

    fehler: Mapped[list[ImportFehler]] = relationship(
        back_populates="importlauf", order_by="ImportFehler.zeilennummer"
    )


class ImportFehler(Basis):
    """Meldung zu einer Zeile: Fehler (nicht übernommen) oder Hinweis (trotzdem übernommen)."""

    __tablename__ = "import_fehler"

    id: Mapped[int] = mapped_column(primary_key=True)
    importlauf_id: Mapped[int] = mapped_column(ForeignKey("importlaeufe.id"), index=True)
    # Zeilennummer in der Datei, Kopfzeile = 1.
    zeilennummer: Mapped[int]
    grund: Mapped[str] = mapped_column(Text())
    rohzeile: Mapped[str] = mapped_column(Text())
    # True: Zeile wurde trotz Meldung als Schraubvorgang übernommen (z. B. Widerspruch).
    zeile_uebernommen: Mapped[bool] = mapped_column(default=False)

    importlauf: Mapped[Importlauf] = relationship(back_populates="fehler")


class SchraubdatenRohzeile(Basis):
    """Jede gelieferte Datenzeile unverändert, auch Duplikate und fehlerhafte Zeilen.

    Die Feldspalten enthalten die Werte als Text, genau wie geliefert; leer, wenn die
    Zeile weniger Felder hatte. `rohtext` ist die vollständige Originalzeile.
    """

    __tablename__ = "schraubdaten_rohzeilen"

    id: Mapped[int] = mapped_column(primary_key=True)
    importlauf_id: Mapped[int] = mapped_column(ForeignKey("importlaeufe.id"), index=True)
    zeilennummer: Mapped[int]
    rohtext: Mapped[str] = mapped_column(Text())
    verarbeitung: Mapped[str] = mapped_column(String(16))
    schraubfall_schluessel: Mapped[str | None] = mapped_column(String(128), index=True)
    schraubvorgang_id: Mapped[int | None] = mapped_column(
        ForeignKey("schraubvorgaenge.id"), index=True
    )
    # Felder in Lieferreihenfolge (CSV-Spalte in Klammern)
    produktionszeitpunkt: Mapped[str | None] = mapped_column(Text())  # production_timestamp
    ingestion_batch: Mapped[str | None] = mapped_column(Text())  # ingestion_batch
    produkt_kennung: Mapped[str | None] = mapped_column(Text())  # product_id
    variantenkennung: Mapped[str | None] = mapped_column(Text())  # product_variant
    traegerkennung: Mapped[str | None] = mapped_column(Text())  # fixture_carrier
    schraubstellen_kennung: Mapped[str | None] = mapped_column(Text())  # screw_point_id
    positionsnummer: Mapped[str | None] = mapped_column(Text())  # position_number
    sequenznummer: Mapped[str | None] = mapped_column(Text())  # sequence_number
    stationsnummer: Mapped[str | None] = mapped_column(Text())  # station
    station_sps: Mapped[str | None] = mapped_column(Text())  # station_plc
    beschreibung: Mapped[str | None] = mapped_column(Text())  # description
    status: Mapped[str | None] = mapped_column(Text())  # status
    sps_status: Mapped[str | None] = mapped_column(Text())  # plc_status
    versuchsanzahl: Mapped[str | None] = mapped_column(Text())  # attempt_count
    drehmoment_min_nm: Mapped[str | None] = mapped_column(Text())  # torque_min_nm
    drehmoment_max_nm: Mapped[str | None] = mapped_column(Text())  # torque_max_nm
    drehmoment_ist_nm: Mapped[str | None] = mapped_column(Text())  # torque_actual_nm
    drehmoment_status: Mapped[str | None] = mapped_column(Text())  # torque_status
    winkel_min_grad: Mapped[str | None] = mapped_column(Text())  # angle_min_deg
    winkel_max_grad: Mapped[str | None] = mapped_column(Text())  # angle_max_deg
    winkel_ist_grad: Mapped[str | None] = mapped_column(Text())  # angle_actual_deg
    winkel_status: Mapped[str | None] = mapped_column(Text())  # angle_status
