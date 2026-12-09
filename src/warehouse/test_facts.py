

from datetime import date
from uuid import UUID
from unittest.mock import MagicMock

import pytest

from src.warehouse.facts import load_customer_snapshot


@pytest.fixture
def mocked_engine(monkeypatch):
    engine = MagicMock()
    connection = engine.begin.return_value.__enter__.return_value

    monkeypatch.setattr(
        "src.warehouse.facts.get_engine",
        lambda: engine,
    )

    return engine, connection


def _scalar_result(value):
    result = MagicMock()
    result.scalar_one.return_value = value
    return result


def _manifest_result(row):
    result = MagicMock()
    result.mappings.return_value.one_or_none.return_value = row
    return result


def _aggregate_result(row):
    result = MagicMock()
    result.mappings.return_value.one.return_value = row
    return result


def _customer_result(rows):
    result = MagicMock()
    result.mappings.return_value.all.return_value = rows
    return result


def _manifest(
    date_key=20261208,
    expected=14,
    inserted=14,
    status="completed",
):
    return {
        "snapshot_date_key": date_key,
        "expected_customer_count": expected,
        "inserted_customer_count": inserted,
        "status": status,
    }


def _existing_run(count=0, min_date=None, max_date=None):
    return {
        "row_count": count,
        "min_date_key": min_date,
        "max_date_key": max_date,
    }


def _new_snapshot_side_effects(
    customers,
    inserted_count,
    completion_count=1,
    orphan_count=0,
):
    manifest_insert = MagicMock()

    fact_insert = MagicMock()
    fact_insert.rowcount = inserted_count

    completion_update = MagicMock()
    completion_update.rowcount = completion_count

    return [
        MagicMock(),  # Fact table lock
        MagicMock(),  # Customer dimension lock
        _scalar_result(True),  # Date exists
        _manifest_result(None),  # No existing manifest
        _scalar_result(orphan_count),  # No orphan fact records
        _customer_result(customers),  # Current customers
        manifest_insert,  # Insert running manifest
        fact_insert,  # Insert fact rows
        completion_update,  # Mark manifest completed
    ]


def test_snapshot_loader_inserts_current_customers(mocked_engine):
    engine, connection = mocked_engine

    customers = [
        {"customer_key": 10},
        {"customer_key": 11},
        {"customer_key": 12},
    ]

    connection.execute.side_effect = _new_snapshot_side_effects(
        customers,
        inserted_count=3,
    )

    run_id = UUID("11111111-1111-4111-8111-111111111111")

    result = load_customer_snapshot(
        date(2026, 12, 8),
        run_id,
    )

    assert result == {
        "snapshot_run_id": str(run_id),
        "snapshot_date": "2026-12-08",
        "inserted_rows": 3,
        "already_processed": False,
    }

    manifest_call = connection.execute.call_args_list[6]
    manifest_params = manifest_call.args[1]

    assert manifest_params["run_id"] == run_id
    assert manifest_params["date_key"] == 20261208
    assert manifest_params["expected_count"] == 3

    fact_call = connection.execute.call_args_list[7]
    fact_params = fact_call.args[1]

    assert len(fact_params) == 3
    assert [row["customer_key"] for row in fact_params] == [
        10,
        11,
        12,
    ]

    assert all(
        row["date_key"] == 20261208
        and row["run_id"] == run_id
        for row in fact_params
    )

    assert all(
        "customer_count" not in row
        for row in fact_params
    )

    completion_call = connection.execute.call_args_list[8]

    assert completion_call.args[1]["inserted_count"] == 3
    assert completion_call.args[1]["run_id"] == run_id

    assert connection.execute.call_count == 9
    assert engine.begin.call_count == 1
    assert engine.dispose.call_count == 1


def test_snapshot_loader_generates_run_id_when_omitted(
    mocked_engine,
):
    engine, connection = mocked_engine

    connection.execute.side_effect = _new_snapshot_side_effects(
        [{"customer_key": 10}],
        inserted_count=1,
    )

    result = load_customer_snapshot(date(2026, 12, 8))

    assert UUID(result["snapshot_run_id"])
    assert result["inserted_rows"] == 1
    assert result["already_processed"] is False

    engine.dispose.assert_called_once()


def test_snapshot_loader_skips_completed_run(mocked_engine):
    engine, connection = mocked_engine

    run_id = UUID("22222222-2222-4222-8222-222222222222")

    connection.execute.side_effect = [
        MagicMock(),  # Fact table lock
        MagicMock(),  # Customer dimension lock
        _scalar_result(True),  # Date exists
        _manifest_result(_manifest()),
        _aggregate_result(
            _existing_run(
                count=14,
                min_date=20261208,
                max_date=20261208,
            )
        ),
    ]

    result = load_customer_snapshot(
        date(2026, 12, 8),
        run_id,
    )

    assert result == {
        "snapshot_run_id": str(run_id),
        "snapshot_date": "2026-12-08",
        "inserted_rows": 0,
        "already_processed": True,
    }

    assert connection.execute.call_count == 5
    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_run_id_for_another_date(
    mocked_engine,
):
    engine, connection = mocked_engine

    run_id = UUID("33333333-3333-4333-8333-333333333333")

    connection.execute.side_effect = [
        MagicMock(),
        MagicMock(),
        _scalar_result(True),
        _manifest_result(_manifest(date_key=20261207)),
    ]

    with pytest.raises(ValueError, match="another snapshot date"):
        load_customer_snapshot(
            date(2026, 12, 8),
            run_id,
        )

    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_incomplete_manifest(mocked_engine):
    engine, connection = mocked_engine

    run_id = UUID("44444444-4444-4444-8444-444444444444")

    connection.execute.side_effect = [
        MagicMock(),
        MagicMock(),
        _scalar_result(True),
        _manifest_result(
            _manifest(
                expected=14,
                inserted=5,
                status="running",
            )
        ),
    ]

    with pytest.raises(RuntimeError, match="not completed"):
        load_customer_snapshot(
            date(2026, 12, 8),
            run_id,
        )

    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_inconsistent_completed_run(
    mocked_engine,
):
    engine, connection = mocked_engine

    run_id = UUID("55555555-5555-4555-8555-555555555555")

    connection.execute.side_effect = [
        MagicMock(),
        MagicMock(),
        _scalar_result(True),
        _manifest_result(_manifest()),
        _aggregate_result(
            _existing_run(
                count=13,
                min_date=20261208,
                max_date=20261208,
            )
        ),
    ]

    with pytest.raises(RuntimeError, match="inconsistent"):
        load_customer_snapshot(
            date(2026, 12, 8),
            run_id,
        )

    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_orphan_fact_records(mocked_engine):
    engine, connection = mocked_engine

    connection.execute.side_effect = [
        MagicMock(),
        MagicMock(),
        _scalar_result(True),
        _manifest_result(None),
        _scalar_result(1),
    ]

    with pytest.raises(RuntimeError, match="without"):
        load_customer_snapshot(date(2026, 12, 8))

    assert connection.execute.call_count == 5
    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_missing_date(mocked_engine):
    engine, connection = mocked_engine

    connection.execute.side_effect = [
        MagicMock(),
        MagicMock(),
        _scalar_result(False),
    ]

    with pytest.raises(ValueError, match="does not exist"):
        load_customer_snapshot(date(2036, 1, 1))

    assert connection.execute.call_count == 3
    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_empty_customer_dimension(
    mocked_engine,
):
    engine, connection = mocked_engine

    connection.execute.side_effect = [
        MagicMock(),
        MagicMock(),
        _scalar_result(True),
        _manifest_result(None),
        _scalar_result(0),
        _customer_result([]),
    ]

    with pytest.raises(RuntimeError, match="no current customer"):
        load_customer_snapshot(date(2026, 12, 8))

    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_invalid_date_before_database(
    mocked_engine,
):
    engine, _ = mocked_engine

    with pytest.raises(TypeError, match="datetime.date"):
        load_customer_snapshot("2026-12-08")

    engine.begin.assert_not_called()
    engine.dispose.assert_not_called()


def test_snapshot_loader_rejects_invalid_run_id_before_database(
    mocked_engine,
):
    engine, _ = mocked_engine

    with pytest.raises(ValueError, match="valid UUID"):
        load_customer_snapshot(
            date(2026, 12, 8),
            "not-a-valid-uuid",
        )

    engine.begin.assert_not_called()
    engine.dispose.assert_not_called()


def test_snapshot_loader_rejects_unexpected_insert_count(
    mocked_engine,
):
    engine, connection = mocked_engine

    connection.execute.side_effect = _new_snapshot_side_effects(
        [{"customer_key": 10}],
        inserted_count=0,
    )

    with pytest.raises(RuntimeError, match="does not match"):
        load_customer_snapshot(date(2026, 12, 8))

    engine.dispose.assert_called_once()


def test_snapshot_loader_rejects_failed_manifest_completion(
    mocked_engine,
):
    engine, connection = mocked_engine

    connection.execute.side_effect = _new_snapshot_side_effects(
        [{"customer_key": 10}],
        inserted_count=1,
        completion_count=0,
    )

    with pytest.raises(RuntimeError, match="marked completed"):
        load_customer_snapshot(date(2026, 12, 8))

    engine.dispose.assert_called_once()


def test_snapshot_loader_disposes_engine_after_database_failure(
    mocked_engine,
):
    engine, connection = mocked_engine

    connection.execute.side_effect = RuntimeError(
        "Simulated snapshot database failure"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated snapshot database failure",
    ):
        load_customer_snapshot(date(2026, 12, 8))

    engine.begin.assert_called_once()
    engine.dispose.assert_called_once()
