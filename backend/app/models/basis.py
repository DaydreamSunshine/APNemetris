"""Gemeinsame Basis aller ORM-Modelle."""

from datetime import UTC, datetime

from sqlalchemy import DateTime, Dialect, MetaData
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

# Feste Namen für Constraints, damit Alembic sie später gezielt ändern kann.
NAMENSKONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Basis(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMENSKONVENTION)


class UtcZeitpunkt(TypeDecorator[datetime]):
    """Zeitpunkt, der immer als UTC gespeichert und mit Zeitzone gelesen wird.

    SQLite kennt keine Zeitzonen und liefert sonst naive Werte zurück, die das
    Frontend als Ortszeit deuten würde.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Zeitpunkt ohne Zeitzone; bitte mit tzinfo übergeben.")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


def jetzt_utc() -> datetime:
    return datetime.now(UTC)
