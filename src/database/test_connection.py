

from sqlalchemy import text

from src.database.connection import get_engine


def test_database_connection_returns_server_metadata():
    engine = get_engine()

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        current_database() AS database_name,
                        current_user AS connected_user,
                        version() AS postgres_version;
                """)
            )

            row = result.mappings().one()

            assert row["database_name"]
            assert row["connected_user"]
            assert "PostgreSQL" in row["postgres_version"]

    finally:
        if engine is not None:
           engine.dispose()
