import pytest

from src.config import Settings


def test_valid_configuration_passes():
    Settings.validate()


def test_empty_database_host_is_rejected(monkeypatch):
    monkeypatch.setattr(Settings, "POSTGRES_HOST", "")

    with pytest.raises(ValueError, match="POSTGRES_HOST"):
        Settings.validate()


@pytest.mark.parametrize(
    "port",
    [0, -1, 65536],
)
def test_invalid_database_port_is_rejected(monkeypatch, port):
    monkeypatch.setattr(Settings, "POSTGRES_PORT", port)

    with pytest.raises(ValueError, match="POSTGRES_PORT"):
        Settings.validate()


@pytest.mark.parametrize(
    "timeout",
    [0, -1],
)
def test_invalid_connection_timeout_is_rejected(monkeypatch, timeout):
    monkeypatch.setattr(Settings, "DB_CONNECT_TIMEOUT", timeout)

    with pytest.raises(ValueError, match="DB_CONNECT_TIMEOUT"):
        Settings.validate()


@pytest.mark.parametrize(
    "setting",
    ["POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD"],
)
def test_missing_database_credentials_are_rejected(
    monkeypatch, setting
):
    monkeypatch.setattr(Settings, setting, None)

    with pytest.raises(ValueError, match=setting):
        Settings.validate_database_settings()


def test_empty_database_credentials_are_rejected(monkeypatch):
    monkeypatch.setattr(Settings, "POSTGRES_PASSWORD", "   ")

    with pytest.raises(ValueError, match="POSTGRES_PASSWORD"):
        Settings.validate_database_settings()