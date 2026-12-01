"""Alembic environment. Set DATABASE_URL to override the URL in alembic.ini."""

from __future__ import annotations

import os

from alembic import context
from sqlalchemy import engine_from_config, pool

from apps.api import models  # noqa: F401 - registers tables on Base.metadata
from apps.api.db import Base

config = context.config
if os.getenv("DATABASE_URL"):
    config.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])
target_metadata = Base.metadata


def run_migrations() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
