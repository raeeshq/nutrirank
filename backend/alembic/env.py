from logging.config import fileConfig

from sqlalchemy import create_engine, pool

from alembic import context
from app.core.config import settings
from app.database.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# every model must be imported in app/database/models/__init__.py
# so it is registered on Base.metadata for 'autogenerate'
target_metadata = Base.metadata

# Use the URL directly, not via Alembic's config
DATABASE_URL = settings.database.url.get_secret_value()


def include_object(obj, name, type_, reflected, compare_to) -> bool:
    """Leave out tables in Supabase's auth schema, which are declared only for foreign keys."""
    return not (type_ == "table" and obj.schema == "auth")


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        include_object=include_object,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(DATABASE_URL, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
