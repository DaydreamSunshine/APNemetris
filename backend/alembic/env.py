from logging.config import fileConfig

from alembic import context
from app.datenbank import engine_erstellen
from app.konfiguration import einstellungen_laden
from app.models import Basis  # importiert alle Modelle
from app.models.basis import UtcZeitpunkt

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Basis.metadata
datenbank_url = einstellungen_laden().datenbank_url


def typ_rendern(art: str, objekt: object, autogen_context: object) -> str | bool:
    # Eigene Spaltentypen als Basistyp in die Migration schreiben, damit
    # Migrationen nicht vom Anwendungscode abhängen.
    if art == "type" and isinstance(objekt, UtcZeitpunkt):
        return "sa.DateTime()"
    return False


def run_migrations_offline() -> None:
    context.configure(
        url=datenbank_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
        render_item=typ_rendern,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = engine_erstellen(datenbank_url)
    with engine.connect() as verbindung:
        context.configure(
            connection=verbindung,
            target_metadata=target_metadata,
            # SQLite kann Spalten kaum per ALTER TABLE ändern; der Batch-Modus
            # baut die Tabelle bei Bedarf neu auf.
            render_as_batch=True,
            render_item=typ_rendern,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
