"""Regression coverage for the shared database engine factory."""

from concurrent.futures import ThreadPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import sqlalchemy
from sqlalchemy import text

from backend.app.core import config
from backend.app.database import connection


@pytest.mark.parametrize(
    "url", ["sqlite:///:memory:", "sqlite+pysqlite:///:memory:"]
)
def test_sqlite_connections_keep_foreign_keys_and_allow_thread_handoff(url):
    engine = connection.create_database_engine(url)
    try:
        with engine.connect() as db:
            assert db.scalar(text("PRAGMA foreign_keys")) == 1

            # The worker uses the connection only after the main thread's
            # query is finished. No concurrent use of a DBAPI connection.
            with ThreadPoolExecutor(max_workers=1) as pool:
                assert pool.submit(db.scalar, text("SELECT 1")).result() == 1

        # A replacement connection must enable the pragma too.
        engine.dispose()
        with engine.connect() as db:
            assert db.scalar(text("PRAGMA foreign_keys")) == 1
    finally:
        engine.dispose()


def test_postgresql_engine_applies_intended_pool_and_connect_limits():
    url = "postgresql+psycopg://user:password@localhost/test"

    with patch.object(
        connection, "create_engine", wraps=sqlalchemy.create_engine
    ) as create_engine:
        engine = connection.create_database_engine(url)
        try:
            # SQLAlchemy engine construction is lazy: this test never
            # opens a network connection or needs a running PostgreSQL.
            assert engine.pool.size() == 5
            assert engine.pool.timeout() == 10
            assert create_engine.call_count == 1
            assert create_engine.call_args.kwargs == {
                "pool_pre_ping": True,
                "pool_size": 5,
                "max_overflow": 10,
                "pool_timeout": 10,
                "pool_recycle": 1800,
                "connect_args": {"connect_timeout": 5},
            }
        finally:
            engine.dispose()


def test_module_initializes_only_one_engine(monkeypatch):
    monkeypatch.setattr(
        config,
        "get_settings",
        lambda: SimpleNamespace(DATABASE_URL="sqlite:///:memory:"),
    )

    created = []
    real_create_engine = sqlalchemy.create_engine

    def track_engine(*args, **kwargs):
        engine = real_create_engine(*args, **kwargs)
        created.append(engine)
        return engine

    # Import an isolated copy, preserving the engine used by the rest
    # of the test suite and any existing SessionLocal binding.
    spec = spec_from_file_location(
        "backend.app.database._connection_import_test", connection.__file__
    )
    module = module_from_spec(spec)
    monkeypatch.setattr(sqlalchemy, "create_engine", track_engine)

    try:
        spec.loader.exec_module(module)
        assert len(created) == 1
        assert module.engine is created[0]
    finally:
        for engine in created:
            engine.dispose()
