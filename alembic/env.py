from logging.config import fileConfig
import os, sys
from alembic import context
from sqlalchemy import engine_from_config, pool

# Add project root to sys.path
APP_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if APP_ROOT not in sys.path:
    sys.path.insert(0, APP_ROOT)

# Load .env files (dbstack first, then .env overriding)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(APP_ROOT, ".dbstack.env"))
    load_dotenv(os.path.join(APP_ROOT, ".env"), override=True)
except Exception:
    pass

# Import your ORM metadata
from db.models import Base
target_metadata = Base.metadata

# Alembic Config
config = context.config

# Force a SYNC URL for Alembic (convert async->sync if needed)
db_url = os.getenv("DATABASE_URL")
if db_url:
    if db_url.startswith("postgresql+asyncpg://"):
        db_url = db_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
    elif db_url.startswith("postgresql://"):
        # make driver explicit psycopg2
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    config.set_main_option("sqlalchemy.url", db_url)

# logging
if config.config_file_name:
    fileConfig(config.config_file_name)

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
