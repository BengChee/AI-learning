import sqlite3
from collections.abc import Iterator
from contextlib import closing

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# Every row is scoped by user_id. v1 has a single user; auth can later supply a real id.
DEFAULT_USER_ID = "default"


def _set_sqlite_foreign_keys(connection: sqlite3.Connection, _record: object) -> None:
    # SQLite ignores this pragma inside a transaction, including autocommit=False.
    autocommit = connection.autocommit
    connection.autocommit = True
    try:
        with closing(connection.cursor()) as cursor:
            cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        connection.autocommit = autocommit


def enable_sqlite_foreign_keys(engine: Engine) -> None:
    if engine.dialect.name == "sqlite":
        event.listen(engine, "connect", _set_sqlite_foreign_keys)


engine = create_engine(settings.database_url)
enable_sqlite_foreign_keys(engine)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
