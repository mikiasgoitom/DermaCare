import sys
import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# Add the project root to path so we can import all models
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# Import ALL models so Alembic sees every table
from services.auth_service.app.models import *     # noqa: F401, F403
from services.clinic_service.app.models import *   # noqa: F401, F403
from services.case_service.app.models import *     # noqa: F401, F403
from services.ai_service.app.models import *       # noqa: F401, F403
from services.admin_service.app.models import *    # noqa: F401, F403

from shared.db import Base

# Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata from our Base
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    # Convert async URL to sync for Alembic
    if url:
        url = url.replace("postgresql+asyncpg://", "postgresql://")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    # Convert async URL to sync for Alembic
    url = configuration.get("sqlalchemy.url", "")
    if url:
        configuration["sqlalchemy.url"] = url.replace(
            "postgresql+asyncpg://", "postgresql://"
        )

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
