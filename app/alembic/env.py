import sys
from pathlib import Path
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# --- MODIFIED: Add project root to path ---
# This ensures Alembic can find your 'app' module
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
# --- END MODIFIED ---

# --- MODIFIED: Import ONLY your app's models ---
from app import models  # Import your SQLAlchemy models
# --- END MODIFIED ---

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# The 'sqlalchemy.url' is read directly from alembic.ini

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# --- MODIFIED: Set target_metadata to your app's Base ---
# This is the most important part!
target_metadata = models.Base.metadata
# --- END MODIFIED ---

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_val = config.get_main_option("my_important_val")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # --- MODIFIED: Changed config_main_section to config_ini_section ---
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    # --- END MODIFIED ---

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()