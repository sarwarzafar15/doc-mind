from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from threading import Lock
import os

from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session


@lru_cache(maxsize=1)
def engine():
    import psycopg
    return create_engine("postgresql+psycopg://", hide_parameters=True,
        creator=lambda: psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=8,
                                        sslmode="require", prepare_threshold=None),
        pool_size=4, max_overflow=0, pool_timeout=5, pool_pre_ping=True)


def upgrade(db):
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
    with db.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(704321908)"))
        else:
            conn.exec_driver_sql("BEGIN")
        config.attributes["connection"] = conn
        command.upgrade(config, "head")


migration_lock = Lock()


@lru_cache(maxsize=1)
def initialized():
    db = engine()
    upgrade(db)
    return db


@contextmanager
def transaction():
    try:
        with migration_lock:
            db = initialized()
        with Session(db) as session, session.begin():
            session.execute(text("SET LOCAL statement_timeout = '15s'"))
            yield session
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Database unavailable. Check connection and migration status.") from None
