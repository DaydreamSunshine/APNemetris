from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.basis import Basis, UtcZeitpunkt, jetzt_utc


class Schweregrad(StrEnum):
    NORMAL = "Normal"
    INFORMATION = "Information"
    WARNUNG = "Warnung"
    KRITISCH = "Kritisch"
    UNBEKANNT = "Unbekannt"


class AlarmStatus(StrEnum):
    OFFEN = "offen"
    IN_BEARBEITUNG = "in_bearbeitung"
    ERLEDIGT = "erledigt"


class Alarm(Basis):
    """Persistenter Alarm. Genau eine der Kontext-Spalten ist gesetzt (siehe `kontext_typ`)."""

    __tablename__ = "alarme"
    __table_args__ = (
        CheckConstraint(
            "schweregrad IN ('Normal', 'Information', 'Warnung', 'Kritisch', 'Unbekannt')",
            name="schweregrad",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    titel: Mapped[str] = mapped_column(String(255))
    schweregrad: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(32), default=AlarmStatus.OFFEN.value)
    erkannt_am: Mapped[datetime] = mapped_column(UtcZeitpunkt(), default=jetzt_utc)
    # Zeitraum in Ortszeit der Produktionsdaten.
    beginn: Mapped[datetime] = mapped_column(DateTime())
    ende: Mapped[datetime | None] = mapped_column(DateTime())
    # gesamt | schraubstelle | prozessgruppe | produktvariante | werkstuecktraeger
    kontext_typ: Mapped[str] = mapped_column(String(32))
    kontext_bezeichnung: Mapped[str] = mapped_column(String(255), server_default="")
    schraubstelle_id: Mapped[int | None] = mapped_column(ForeignKey("schraubstellen.id"))
    prozessgruppe_id: Mapped[int | None] = mapped_column(ForeignKey("prozessgruppen.id"))
    produktvariante_id: Mapped[int | None] = mapped_column(ForeignKey("produktvarianten.id"))
    werkstuecktraeger_id: Mapped[int | None] = mapped_column(ForeignKey("werkstuecktraeger.id"))
    kennzahl: Mapped[str] = mapped_column(String(64))
    aktueller_wert: Mapped[float]
    referenzwert: Mapped[float | None]
    fallzahl: Mapped[int]
    referenz_fallzahl: Mapped[int | None]
    # Einheit von aktueller_wert/referenzwert, z. B. "Anteil", "°", "Nm", "Produkte".
    einheit: Mapped[str] = mapped_column(String(32), server_default="Anteil")
    # Prüfgröße des Tests (z-Wert), falls die Regel einen Test verwendet.
    pruefgroesse: Mapped[float | None]
    # Beobachtung (Fakten) und Interpretation getrennt halten.
    beobachtung: Mapped[str] = mapped_column(Text())
    interpretation: Mapped[str | None] = mapped_column(Text())
    moegliche_einflussfaktoren: Mapped[str | None] = mapped_column(Text())
    # Regel, Methodik und Schweregrad-Mapping, die zum Alarm geführt haben.
    begruendung: Mapped[str] = mapped_column(Text(), server_default="")
    # Kommagetrennte Schraubstellen, wenn mehrere Treffer gebündelt wurden.
    betroffene: Mapped[str | None] = mapped_column(Text())
    regel_id: Mapped[str] = mapped_column(String(32), server_default="")
    regelwerk_version: Mapped[str] = mapped_column(String(16), server_default="")
    # Analysefenster, z. B. die Datenwelle (ingestion_batch), in der erkannt wurde.
    fenster: Mapped[str] = mapped_column(String(128), server_default="")
    # Deduplizierung: gleiche Regel, Version, Fenster, Kontext, Kennzahl, Richtung.
    fingerabdruck: Mapped[str] = mapped_column(String(64), unique=True)
