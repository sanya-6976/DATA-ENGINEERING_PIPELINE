from datetime import date
from unittest.mock import MagicMock

import pytest

from src.warehouse.loader import load_date_dimension


@pytest.fixture
def mocked_engine(monkeypatch):
    engine = MagicMock()
    connection = engine.begin.return_value.__enter__.return_value

    monkeypatch.setattr(
        "src.warehouse.loader.get_engine",
        lambda: engine,
    )

    return engine, connection


def test_loader_inserts_generated_date_records(mocked_engine):
    engine, connection = mocked_engine
    connection.execute.return_value.rowcount = 3

    inserted = load_date_dimension(
        date(2026, 12, 7),
        date(2026, 12, 9),
    )

    assert inserted == 3
    connection.execute.assert_called_once()
    engine.dispose.assert_called_once()


def test_loader_passes_all_generated_records(mocked_engine):
    _, connection = mocked_engine
    connection.execute.return_value.rowcount = 2

    load_date_dimension(
        date(2026, 12, 7),
        date(2026, 12, 8),
    )

    parameters = connection.execute.call_args.args[1]

    assert len(parameters) == 2
    assert parameters[0]["date_key"] == 20261207
    assert parameters[1]["date_key"] == 20261208


def test_loader_uses_transaction(mocked_engine):
    engine, connection = mocked_engine
    connection.execute.return_value.rowcount = 1

    load_date_dimension(
        date(2026, 12, 8),
        date(2026, 12, 8),
    )

    engine.begin.assert_called_once()
    connection.execute.assert_called_once()


def test_loader_disposes_engine_after_database_failure(mocked_engine):
    engine, connection = mocked_engine
    connection.execute.side_effect = RuntimeError("Simulated database failure")

    with pytest.raises(RuntimeError, match="Simulated database failure"):
        load_date_dimension(
            date(2026, 12, 8),
            date(2026, 12, 8),
        )

    engine.dispose.assert_called_once()


def test_loader_does_not_open_database_for_invalid_dates(
    mocked_engine,
):
    engine, _ = mocked_engine

    with pytest.raises(ValueError):
        load_date_dimension(
            date(2026, 12, 9),
            date(2026, 12, 7),
        )

    engine.begin.assert_not_called()
    engine.dispose.assert_not_called()


# ============================================================
# SCD TYPE 2 CUSTOMER DIMENSION TESTS
# ============================================================

def _mapping_result(rows):
    result = MagicMock()
    result.mappings.return_value.all.return_value = rows
    return result


def _timestamp_result(timestamp):
    result = MagicMock()
    result.scalar_one.return_value = timestamp
    return result


def test_customer_loader_inserts_new_customers(mocked_engine):
    engine, connection = mocked_engine

    observed_at = "2026-12-08T12:00:00Z"

    source_customers = [
        {
            "customer_id": 201,
            "customer_name": "Aarav",
            "city": "Delhi",
            "signup_source": "Website",
            "email": None,
        },
        {
            "customer_id": 205,
            "customer_name": "Diya",
            "city": "Mumbai",
            "signup_source": "Referral",
            "email": None,
        },
    ]

    connection.execute.side_effect = [
        MagicMock(),
        _timestamp_result(observed_at),
        _mapping_result(source_customers),
        _mapping_result([]),
        MagicMock(),
        MagicMock(),
    ]

    from src.warehouse.loader import load_customer_dimension

    result = load_customer_dimension()

    assert result == {
        "inserted_versions": 2,
        "expired_versions": 0,
        "unchanged_customers": 0,
    }

    first_insert = connection.execute.call_args_list[4].args[1]
    second_insert = connection.execute.call_args_list[5].args[1]

    assert first_insert["customer_id"] == 201
    assert first_insert["email"] is None
    assert first_insert["observed_at"] == observed_at

    assert second_insert["customer_id"] == 205

    engine.begin.assert_called_once()
    engine.dispose.assert_called_once()


def test_customer_loader_skips_unchanged_customer(mocked_engine):
    engine, connection = mocked_engine

    customer = {
        "customer_id": 201,
        "customer_name": "Aarav",
        "city": "Delhi",
        "signup_source": "Website",
        "email": None,
    }

    current_customer = {
        "customer_key": 1,
        **customer,
    }

    connection.execute.side_effect = [
        MagicMock(),
        _timestamp_result("2026-12-08T12:00:00Z"),
        _mapping_result([customer]),
        _mapping_result([current_customer]),
    ]

    from src.warehouse.loader import load_customer_dimension

    result = load_customer_dimension()

    assert result == {
        "inserted_versions": 0,
        "expired_versions": 0,
        "unchanged_customers": 1,
    }

    assert connection.execute.call_count == 4
    engine.dispose.assert_called_once()


def test_customer_loader_handles_nullable_attributes(mocked_engine):
    _, connection = mocked_engine

    customer = {
        "customer_id": 201,
        "customer_name": "Aarav",
        "city": None,
        "signup_source": None,
        "email": None,
    }

    current_customer = {
        "customer_key": 1,
        **customer,
    }

    connection.execute.side_effect = [
        MagicMock(),
        _timestamp_result("2026-12-08T12:00:00Z"),
        _mapping_result([customer]),
        _mapping_result([current_customer]),
    ]

    from src.warehouse.loader import load_customer_dimension

    result = load_customer_dimension()

    assert result["unchanged_customers"] == 1
    assert result["inserted_versions"] == 0
    assert result["expired_versions"] == 0


def test_customer_loader_creates_new_version_when_attribute_changes(
    mocked_engine,
):
    engine, connection = mocked_engine

    observed_at = "2026-12-08T12:00:00Z"

    source_customer = {
        "customer_id": 201,
        "customer_name": "Aarav",
        "city": "Pune",
        "signup_source": "Website",
        "email": None,
    }

    current_customer = {
        "customer_key": 10,
        "customer_id": 201,
        "customer_name": "Aarav",
        "city": "Mumbai",
        "signup_source": "Website",
        "email": None,
    }

    expiry_result = MagicMock()
    expiry_result.rowcount = 1

    connection.execute.side_effect = [
        MagicMock(),
        _timestamp_result(observed_at),
        _mapping_result([source_customer]),
        _mapping_result([current_customer]),
        expiry_result,
        MagicMock(),
    ]

    from src.warehouse.loader import load_customer_dimension

    result = load_customer_dimension()

    assert result == {
        "inserted_versions": 1,
        "expired_versions": 1,
        "unchanged_customers": 0,
    }

    expiry_call = connection.execute.call_args_list[4]
    insert_call = connection.execute.call_args_list[5]

    assert expiry_call.args[1]["customer_key"] == 10
    assert expiry_call.args[1]["observed_at"] == observed_at

    assert insert_call.args[1]["customer_id"] == 201
    assert insert_call.args[1]["city"] == "Pune"
    assert insert_call.args[1]["observed_at"] == observed_at

    assert "UPDATE dw.dim_customer" in str(expiry_call.args[0])
    assert "INSERT INTO dw.dim_customer" in str(insert_call.args[0])

    engine.dispose.assert_called_once()


def test_customer_loader_raises_if_old_version_cannot_be_expired(
    mocked_engine,
):
    engine, connection = mocked_engine

    source_customer = {
        "customer_id": 201,
        "customer_name": "Aarav",
        "city": "Pune",
        "signup_source": "Website",
        "email": None,
    }

    current_customer = {
        "customer_key": 10,
        "customer_id": 201,
        "customer_name": "Aarav",
        "city": "Mumbai",
        "signup_source": "Website",
        "email": None,
    }

    expiry_result = MagicMock()
    expiry_result.rowcount = 0

    connection.execute.side_effect = [
        MagicMock(),
        _timestamp_result("2026-12-08T12:00:00Z"),
        _mapping_result([source_customer]),
        _mapping_result([current_customer]),
        expiry_result,
    ]

    from src.warehouse.loader import load_customer_dimension

    with pytest.raises(RuntimeError, match="Expected exactly one current"):
        load_customer_dimension()

    # No replacement version should be inserted after expiry failure.
    assert connection.execute.call_count == 5
    engine.dispose.assert_called_once()


def test_customer_loader_disposes_engine_after_database_failure(
    mocked_engine,
):
    engine, connection = mocked_engine

    connection.execute.side_effect = RuntimeError(
        "Simulated customer warehouse failure"
    )

    from src.warehouse.loader import load_customer_dimension

    with pytest.raises(
        RuntimeError,
        match="Simulated customer warehouse failure",
    ):
        load_customer_dimension()

    engine.begin.assert_called_once()
    engine.dispose.assert_called_once()
