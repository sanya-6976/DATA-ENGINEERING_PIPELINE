
import pytest

from src.ingestion.schema_validator import validate_schema


REQUIRED_COLUMNS = [
    "customer_id",
    "customer_name",
    "city",
    "signup_source",
]


def test_valid_schema_without_optional_email():
    result = validate_schema(REQUIRED_COLUMNS)

    assert result is True


def test_valid_schema_with_optional_email():
    columns = REQUIRED_COLUMNS + ["email"]

    result = validate_schema(columns)

    assert result is True


def test_missing_required_column():
    columns = [
        "customer_id",
        "customer_name",
        "city",
    ]

    with pytest.raises(ValueError, match="Missing columns"):
        validate_schema(columns)


def test_unexpected_column():
    columns = REQUIRED_COLUMNS + ["phone"]

    with pytest.raises(ValueError, match="Unexpected columns"):
        validate_schema(columns)
