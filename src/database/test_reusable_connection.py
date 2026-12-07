from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

from src.database.connection import get_engine


def test_reusable_connection_reuses_pooled_connection(monkeypatch):
    test_engine = create_engine(
        "sqlite://",
        poolclass=QueuePool,
        pool_size=1,
        max_overflow=0,
    )

    monkeypatch.setattr(
        "src.database.connection.create_engine",
        lambda *args, **kwargs: test_engine,
    )

    engine = get_engine()

    try:
        with engine.connect() as first_connection:
            first_dbapi_connection = (
                first_connection.connection.driver_connection
            )

        with engine.connect() as second_connection:
            second_dbapi_connection = (
                second_connection.connection.driver_connection
            )

        assert first_dbapi_connection is second_dbapi_connection

    finally:
        engine.dispose()