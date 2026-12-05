from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database.connection import get_engine


def check_database_health() -> dict[str, str]:
    """
    Check whether the PostgreSQL database is reachable.

    Returns a safe, structured health status without exposing
    database credentials or connection details.
    """

    engine = None

    try:
        engine = get_engine()

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
            "message": "Database connection successful",
        }

    except (SQLAlchemyError, ValueError) as error:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "message": f"Database health check failed ({type(error).__name__})",
        }

    finally:
        if engine is not None:
            engine.dispose()
