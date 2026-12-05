import pytest

from src.config import Settings, SUPPORTED_ENVIRONMENTS


def test_valid_configuration_passes():
    Settings.validate()


def test_default_environment_is_development():
    assert Settings.APP_ENV == "development"


@pytest.mark.parametrize(
    "environment",
    ["development", "production"],
)
def test_supported_environments_are_valid(environment):
    assert environment in SUPPORTED_ENVIRONMENTS


def test_invalid_environment_is_not_supported(monkeypatch):
    monkeypatch.setattr(Settings, "APP_ENV", "testing")

    with pytest.raises(ValueError, match="Unsupported APP_ENV"):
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

@pytest.mark.parametrize(
    "setting,placeholder",
    [
        (
            "POSTGRES_DB",
            "replace_with_production_database",
        ),
        (
            "POSTGRES_USER",
            "replace_with_production_user",
        ),
        (
            "POSTGRES_PASSWORD",
            "replace_with_secure_production_password",
        ),
    ],
)
def test_production_placeholder_credentials_are_rejected(
    monkeypatch, setting, placeholder
):
    # Use dummy credentials so missing settings cannot interfere
    # with the placeholder validation test.
    monkeypatch.setattr(Settings, "APP_ENV", "production")
    monkeypatch.setattr(Settings, "POSTGRES_DB", "test_database")
    monkeypatch.setattr(Settings, "POSTGRES_USER", "test_user")
    monkeypatch.setattr(Settings, "POSTGRES_PASSWORD", "test_password")

    # Replace exactly one credential with its template placeholder.
    monkeypatch.setattr(Settings, setting, placeholder)

    with pytest.raises(
        ValueError,
        match="placeholder values",
    ):
        Settings.validate_database_settings()

def test_production_placeholder_host_is_rejected(monkeypatch):
    # Simulate production environment.
    monkeypatch.setattr(Settings, "APP_ENV", "production")

    # Supply valid dummy credentials.
    monkeypatch.setattr(Settings, "POSTGRES_DB", "test_database")
    monkeypatch.setattr(Settings, "POSTGRES_USER", "test_user")
    monkeypatch.setattr(Settings, "POSTGRES_PASSWORD", "test_password")

    # Set the production host template placeholder.
    monkeypatch.setattr(
        Settings,
        "POSTGRES_HOST",
        "replace_with_production_host",
    )

    with pytest.raises(
        ValueError,
        match="placeholder values",
    ):
        Settings.validate_database_settings()