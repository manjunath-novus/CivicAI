from sqlalchemy import create_engine, event

from ..core.config import get_settings


def create_database_engine(database_url: str):

    options = {
        "pool_pre_ping": True
    }

    # SQLite-specific configuration
    if database_url.startswith("sqlite"):

        options["connect_args"] = {
            "check_same_thread": False
        }

    engine = create_engine(
        database_url,
        **options
    )

    # Enable SQLite foreign key constraints
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, record):

            cursor = connection.cursor()

            cursor.execute("PRAGMA foreign_keys=ON")

            cursor.close()

    return engine


settings = get_settings()


engine = create_database_engine(
    settings.DATABASE_URL
)