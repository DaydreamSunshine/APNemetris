"""Stammdaten: Stationen, Schraubstellen samt Konfiguration, Varianten, Werkstückträger."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.basis import Basis


class Station(Basis):
    __tablename__ = "stationen"

    id: Mapped[int] = mapped_column(primary_key=True)
    stationsnummer: Mapped[str] = mapped_column(String(16), unique=True)


class Schraubstelle(Basis):
    __tablename__ = "schraubstellen"

    id: Mapped[int] = mapped_column(primary_key=True)
    schraubstellen_kennung: Mapped[str] = mapped_column(String(32), unique=True)

    konfigurationen: Mapped[list[SchraubstellenKonfiguration]] = relationship(
        back_populates="schraubstelle"
    )


class SchraubstellenKonfiguration(Basis):
    """Eine gelieferte Kombination aus Position, Station, SPS, Beschreibung und Grenzwerten.

    Ändert sich eines dieser Felder (z. B. Umstellung Station 50 am 06.08.), entsteht
    eine neue Version. Jeder Schraubvorgang verweist auf die mit ihm gelieferte Version.
    """

    __tablename__ = "schraubstellen_konfigurationen"
    __table_args__ = (
        UniqueConstraint(
            "schraubstelle_id",
            "positionsnummer",
            "station_id",
            "station_sps",
            "beschreibung",
            "drehmoment_min_nm",
            "drehmoment_max_nm",
            "winkel_min_grad",
            "winkel_max_grad",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    schraubstelle_id: Mapped[int] = mapped_column(ForeignKey("schraubstellen.id"), index=True)
    positionsnummer: Mapped[int]
    station_id: Mapped[int] = mapped_column(ForeignKey("stationen.id"), index=True)
    station_sps: Mapped[str] = mapped_column(String(16))
    beschreibung: Mapped[str] = mapped_column(String(255))
    drehmoment_min_nm: Mapped[float]
    drehmoment_max_nm: Mapped[float]
    winkel_min_grad: Mapped[float]
    winkel_max_grad: Mapped[float]
    # Zeitraum, in dem diese Version in den Produktionsdaten beobachtet wurde.
    erstmals_gesehen: Mapped[datetime] = mapped_column(DateTime())
    zuletzt_gesehen: Mapped[datetime] = mapped_column(DateTime())

    schraubstelle: Mapped[Schraubstelle] = relationship(back_populates="konfigurationen")
    station: Mapped[Station] = relationship()


class Prozessgruppe(Basis):
    __tablename__ = "prozessgruppen"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    # funktion | station | paar
    typ: Mapped[str] = mapped_column(String(32))


class ProzessgruppenZuordnung(Basis):
    __tablename__ = "prozessgruppen_zuordnungen"

    prozessgruppe_id: Mapped[int] = mapped_column(ForeignKey("prozessgruppen.id"), primary_key=True)
    schraubstelle_id: Mapped[int] = mapped_column(ForeignKey("schraubstellen.id"), primary_key=True)


class Produktvariante(Basis):
    __tablename__ = "produktvarianten"

    id: Mapped[int] = mapped_column(primary_key=True)
    variantenkennung: Mapped[str] = mapped_column(String(64), unique=True)


class Werkstuecktraeger(Basis):
    __tablename__ = "werkstuecktraeger"

    id: Mapped[int] = mapped_column(primary_key=True)
    traegerkennung: Mapped[str] = mapped_column(String(32), unique=True)
