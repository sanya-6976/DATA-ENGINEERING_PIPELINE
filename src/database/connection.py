from sqlalchemy import URL, create_engine

from src.config import settings


def get_engine():
    """
    Create and return a reusable PostgreSQL engine
    using centralized application settings.
    """

    # Validate configuration before creating the connection.
    settings.validate_database_settings()

    # Build the database URL safely.
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        host=settings.POSTGRES_HOST,
        port=settings.POSTGRES_PORT,
        database=settings.POSTGRES_DB,
    )

    # Create and return the SQLAlchemy engine.
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={
            "connect_timeout": settings.DB_CONNECT_TIMEOUT
        }
    )