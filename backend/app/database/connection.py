from sqlalchemy import create_engine, event

from ..core.config import get_settings
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from backend.app.core.config import get_settings


settings = get_settings()

database_url = make_url(
    str(settings.DATABASE_URL)
)

is_sqlite = (
    database_url.get_backend_name()
    == "sqlite"
)

engine_options = {
    "pool_pre_ping": True,
}

if is_sqlite:

    engine_options["connect_args"] = {
        "check_same_thread": False,
    }

else:

    engine_options.update({
        "pool_size": 5,

        "max_overflow": 10,

        "pool_timeout": 10,

        "pool_recycle": 1800,

        "connect_args": {
            "connect_timeout": 5,
        },
    })

engine = create_engine(
    database_url,
    **engine_options,
)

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