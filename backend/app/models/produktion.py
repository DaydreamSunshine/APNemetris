"""Produktionsdaten: Produkte, Schraubfälle und die einzelnen Schraubvorgänge (CSV-Zeilen)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.basis import Basis
from app.models.stammdaten import (
    Produktvariante,
    Schraubstelle,
    SchraubstellenKonfiguration,
    Werkstuecktraeger,
)

SCHLUESSEL_TRENNER = "_"


def schraubfall_schluessel_bilden(produkt_kennung: str, schraubstellen_kennung: str) -> str:
    """Fachlicher Schlüssel eines Schraubfalls, z. B. `PRODUCT-002926_A-FS-7`."""
    return f"{produkt_kennung}{SCHLUESSEL_TRENNER}{schraubstellen_kennung}"


class Produkt(Basis):
    __tablename__ = "produkte"

    id: Mapped[int] = mapped_column(primary_key=True)
    produkt_kennung: Mapped[str] = mapped_column(String(64), unique=True)
    produktvariante_id: Mapped[int] = mapped_column(ForeignKey("produktvarianten.id"), index=True)
    werkstuecktraeger_id: Mapped[int] = mapped_column(
        ForeignKey("werkstuecktraeger.id"), index=True
    )
    # Ortszeit der Anlage, wie geliefert (ISO-8601 ohne Zeitzone).
    produktionszeitpunkt: Mapped[datetime] = mapped_column(DateTime(), index=True)
    importlauf_id: Mapped[int] = mapped_column(ForeignKey("importlaeufe.id"), index=True)

    produktvariante: Mapped[Produktvariante] = relationship()
    werkstuecktraeger: Mapped[Werkstuecktraeger] = relationship()
    schraubfaelle: Mapped[list[Schraubfall]] = relationship(back_populates="produkt")


class Schraubfall(Basis):
    """Ein Schraubfall = Produkt + Schraubstelle; fasst Erstversuch und Endergebnis zusammen."""

    __tablename__ = "schraubfaelle"
    __table_args__ = (UniqueConstraint("produkt_id", "schraubstelle_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    schraubfall_schluessel: Mapped[str] = mapped_column(String(128), unique=True)
    produkt_id: Mapped[int] = mapped_column(ForeignKey("produkte.id"), index=True)
    schraubstelle_id: Mapped[int] = mapped_column(ForeignKey("schraubstellen.id"), index=True)
    # Aus dem Erstversuch (Status 10) abgeleitet; leer, solange er nicht geliefert wurde.
    ist_fttq: Mapped[bool | None]
    ist_nacharbeit: Mapped[bool | None]
    ist_nok_erstversuch: Mapped[bool | None]

    produkt: Mapped[Produkt] = relationship(back_populates="schraubfaelle")
    schraubstelle: Mapped[Schraubstelle] = relationship()
    schraubvorgaenge: Mapped[list[Schraubvorgang]] = relationship(back_populates="schraubfall")


class Schraubvorgang(Basis):
    """Eine CSV-Zeile: Erstversuch (Status `10`) oder finales Ergebnis (Status `00`).

    `schraubfall_schluessel` steht in jeder Zeile, damit beide Zeilen eines
    Schraubprozesses direkt über diese Spalte selektiert werden können.
    """

    __tablename__ = "schraubvorgaenge"
    __table_args__ = (UniqueConstraint("schraubfall_schluessel", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    schraubfall_id: Mapped[int] = mapped_column(ForeignKey("schraubfaelle.id"), index=True)
    schraubfall_schluessel: Mapped[str] = mapped_column(String(128), index=True)
    status: Mapped[str] = mapped_column(String(2))
    sequenznummer: Mapped[int]
    sps_status: Mapped[str] = mapped_column(String(1))
    versuchsanzahl: Mapped[int]
    drehmoment_ist_nm: Mapped[float]
    drehmoment_status: Mapped[str] = mapped_column(String(2))
    winkel_ist_grad: Mapped[float]
    winkel_status: Mapped[str] = mapped_column(String(2))
    konfiguration_id: Mapped[int] = mapped_column(
        ForeignKey("schraubstellen_konfigurationen.id"), index=True
    )
    ingestion_batch: Mapped[str] = mapped_column(String(64))
    importlauf_id: Mapped[int] = mapped_column(ForeignKey("importlaeufe.id"), index=True)

    schraubfall: Mapped[Schraubfall] = relationship(back_populates="schraubvorgaenge")
    konfiguration: Mapped[SchraubstellenKonfiguration] = relationship()
