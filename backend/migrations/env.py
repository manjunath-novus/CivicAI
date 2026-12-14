from logging.config import fileConfig

from alembic import context

from backend.app.core.config import get_settings

from backend.app.database.base import Base

from backend.app.database.connection import (
    create_database_engine
)

# Import all models so that their tables are
# registered in SQLAlchemy metadata.

from backend.app import models


# ==========================================
# ALEMBIC CONFIGURATION
# ==========================================


config = context.config


if config.config_file_name is not None:

    fileConfig(config.config_file_name)


settings = get_settings()


target_metadata = Base.metadata


# ==========================================
# OFFLINE MIGRATIONS
# ==========================================


def run_migrations_offline() -> None:

    """Generate migration SQL without connecting to the database."""

    context.configure(

        url=settings.DATABASE_URL,

        target_metadata=target_metadata,

        literal_binds=True,

        dialect_opts={
            "paramstyle": "named"
        },

        compare_type=True
    )

    with context.begin_transaction():

        context.run_migrations()


# ==========================================
# ONLINE MIGRATIONS
# ==========================================


def run_migrations_online() -> None:

    """Execute migrations against the configured database."""

    connectable = create_database_engine(
        settings.DATABASE_URL
    )

    try:

        with connectable.connect() as connection:

            context.configure(

                connection=connection,

                target_metadata=target_metadata,

                compare_type=True,

                render_as_batch=(
                    connection.dialect.name == "sqlite"
                )
            )

            with context.begin_transaction():

                context.run_migrations()

    finally:

        connectable.dispose()


# ==========================================
# EXECUTE MIGRATION
# ==========================================


if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()