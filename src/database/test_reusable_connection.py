from sqlalchemy import text 

from src.database.connection import get_engine

def test_reusable_connection_returns_database_and_users():
    engine = get_engine()

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), current_user;")
            )
            database_name, username = result.one()

            assert database_name is not None
            assert username is not None

    finally:
        engine.dispose()
