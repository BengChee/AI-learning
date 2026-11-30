from sqlalchemy import create_engine

from alembic import context
from app.config import settings
from app.db import Base
from app.models import booking, expense, geocode_cache, place, route_cache, trip  # noqa: F401  (registers tables on Base.metadata)

target_metadata = Base.metadata


def run_migrations_online() -> None:
    # Keep migration connections separate: SQLite table copies require foreign keys off.
    engine = create_engine(settings.database_url)
    try:
        with engine.begin() as connection:
            if connection.dialect.name == "sqlite":
                # Legacy sqlite3 mode otherwise leaves initial DDL outside the transaction.
                connection.exec_driver_sql("BEGIN IMMEDIATE")
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations_online()
