"""Create database engines with shared runtime and migration settings."""

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, make_url

from ..core.config import get_settings


def create_database_engine(database_url: str) -> Engine:
    """Create a configured engine without opening a database connection."""

    url = make_url(database_url)
    backend = url.get_backend_name()

    options = {"pool_pre_ping": True}

    if backend == "sqlite":
        options["connect_args"] = {"check_same_thread": False}

    elif backend == "postgresql":
        options.update(
            {
                "pool_size": 5,
                "max_overflow": 10,
                "pool_timeout": 10,
                "pool_recycle": 1800,
                "connect_args": {"connect_timeout": 5},
            }
        )

    engine = create_engine(url, **options)

    if backend == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, record):
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

    return engine


engine = create_database_engine(get_settings().DATABASE_URL)
