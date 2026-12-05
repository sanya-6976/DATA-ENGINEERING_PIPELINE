from unittest.mock import MagicMock, patch

from sqlalchemy.exc import OperationalError

from src.database.health_check import check_database_health


@patch("src.database.health_check.get_engine")
def test_database_health_returns_healthy_when_connection_succeeds(mock_get_engine):
    engine = MagicMock()
    connection = MagicMock()

    mock_get_engine.return_value = engine
    engine.connect.return_value.__enter__.return_value = connection

    result = check_database_health()

    assert result == {
        "status": "healthy",
        "database": "connected",
        "message": "Database connection successful",
    }

    connection.execute.assert_called_once()
    engine.dispose.assert_called_once()


@patch("src.database.health_check.get_engine")
def test_database_health_returns_unhealthy_when_connection_fails(mock_get_engine):
    engine = MagicMock()
    connection = MagicMock()

    mock_get_engine.return_value = engine
    engine.connect.return_value.__enter__.return_value = connection

    connection.execute.side_effect = OperationalError(
        "SELECT 1",
        {},
        Exception("Simulated database connection failure"),
    )

    result = check_database_health()

    assert result["status"] == "unhealthy"
    assert result["database"] == "disconnected"
    assert "OperationalError" in result["message"]

    engine.dispose.assert_called_once()


@patch("src.database.health_check.get_engine")
def test_database_health_returns_unhealthy_when_engine_creation_fails(mock_get_engine):
    mock_get_engine.side_effect = ValueError("Invalid database configuration")

    result = check_database_health()

    assert result == {
        "status": "unhealthy",
        "database": "disconnected",
        "message": "Database health check failed (ValueError)",
    }
