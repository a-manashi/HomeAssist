"""Alembic migration environment."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings
from app.database.base import Base
from app.database.session import MYSQL_UTC_CONNECT_ARGS
from app.modules.auth import models as _auth_models  # noqa: F401
from app.modules.catalog import models as _catalog_models  # noqa: F401
from app.modules.users import models as _user_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
settings = get_settings()
# Reuse the application URL builder. Escape '%' for ConfigParser interpolation
# so percent-encoded credentials (e.g. %40 for '@') are preserved.
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))


def get_database_url() -> str:
    """Return the real DB URL after ConfigParser interpolation undoes '%%'."""
    url = config.get_main_option("sqlalchemy.url")
    if not url:
        return settings.database_url
    return url


def run_migrations_offline() -> None:
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # Connect directly with the application URL to avoid engine_from_config
    # re-reading/interpolating the ConfigParser value inconsistently.
    connectable = create_engine(
        get_database_url(),
        connect_args=MYSQL_UTC_CONNECT_ARGS,
        poolclass=pool.NullPool,
        future=True,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
