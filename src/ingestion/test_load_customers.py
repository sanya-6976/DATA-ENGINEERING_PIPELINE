

import csv
from unittest.mock import MagicMock, call , patch
from sqlalchemy.exc import OperationalError
from sqlalchemy import create_engine ,text
from sqlalchemy.exc import IntegrityError , OperationalError

import pytest

import pytest

from src.ingestion import extract_csv
from src.ingestion import load_customers as pipeline
from src.ingestion import save_rejected


def test_complete_etl_pipeline_with_duplicate_records(
    tmp_path, monkeypatch
):
    input_file = tmp_path / "customers.csv"

    records = [
        {
            "customer_id": "501",
            "customer_name": "Aarav",
            "city": "Delhi",
            "signup_source": "Website",
        },
        {
            "customer_id": "501",
            "customer_name": "Diya",
            "city": "Mumbai",
            "signup_source": "Referral",
        },
        {
            "customer_id": "502",
            "customer_name": "Rohan",
            "city": "Pune",
            "signup_source": "Website",
        },
    ]

    with input_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "customer_id",
                "customer_name",
                "city",
                "signup_source",
            ],
        )
        writer.writeheader()
        writer.writerows(records)

    monkeypatch.setattr(pipeline, "CSV_PATH", input_file)
    monkeypatch.setattr(extract_csv, "CSV_PATH", input_file)

    monkeypatch.setattr(save_rejected, "REJECTED_DIR", tmp_path)

    engine = MagicMock()
    connection = MagicMock()

    engine.begin.return_value.__enter__.return_value = connection
    connection.execute.return_value.rowcount = 1

    monkeypatch.setattr(pipeline, "get_engine", lambda: engine)

    pipeline.load_customers()

    connection.execute.assert_called_once()

    executed_records = connection.execute.call_args.args[1]

    assert len(executed_records) == 1
    assert executed_records[0]["customer_id"] == 502

    rejected_files = list(tmp_path.glob("rejected_customers_ETL-*.csv"))
    assert len(rejected_files) == 1

    with rejected_files[0].open("r", newline="", encoding="utf-8") as file:
        rejected_rows = list(csv.DictReader(file))

    assert len(rejected_rows) == 2
    assert rejected_rows[0]["customer_id"] == "501"
    assert rejected_rows[1]["customer_id"] == "501"

    engine.dispose.assert_called_once()


def test_pipeline_skips_database_when_all_records_are_rejected(
    tmp_path, monkeypatch
):
    input_file = tmp_path / "customers.csv"

    records = [
        {
            "customer_id": "601",
            "customer_name": "Aarav",
            "city": "Delhi",
            "signup_source": "Website",
        },
        {
            "customer_id": "601",
            "customer_name": "Diya",
            "city": "Mumbai",
            "signup_source": "Referral",
        },
    ]

    with input_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "customer_id",
                "customer_name",
                "city",
                "signup_source",
            ],
        )
        writer.writeheader()
        writer.writerows(records)

    monkeypatch.setattr(pipeline, "CSV_PATH", input_file)
    monkeypatch.setattr(extract_csv, "CSV_PATH", input_file)

    monkeypatch.setattr(save_rejected, "REJECTED_DIR", tmp_path)

    mock_get_engine = MagicMock()
    monkeypatch.setattr(pipeline, "get_engine", mock_get_engine)

    pipeline.load_customers()

    mock_get_engine.assert_not_called()

    rejected_files = list(tmp_path.glob("rejected_customers_ETL-*.csv"))
    assert len(rejected_files) == 1

    with rejected_files[0].open("r", newline="", encoding="utf-8") as file:
        rejected_rows = list(csv.DictReader(file))

    assert len(rejected_rows) == 2
    assert all(row["customer_id"] == "601" for row in rejected_rows)


def test_pipeline_stops_when_csv_schema_is_invalid(
    tmp_path, monkeypatch
):
    input_file = tmp_path / "customers.csv"

    # Step 1: Create CSV with an unexpected column.
    with input_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "customer_id",
            "customer_name",
            "city",
            "signup_source",
            "unexpected_column",
        ])

    # Step 2: Configure pipeline path.
    monkeypatch.setattr(pipeline, "CSV_PATH", input_file)

    # Step 3: Mock extraction and database connection.
    mock_extract = MagicMock()
    mock_get_engine = MagicMock()

    monkeypatch.setattr(pipeline, "extract_customers", mock_extract)
    monkeypatch.setattr(pipeline, "get_engine", mock_get_engine)

    # Step 4: Pipeline must reject the invalid schema.
    with pytest.raises(ValueError, match="Unexpected columns"):
        pipeline.load_customers()

    # Step 5: Neither extraction nor database access should happen.
    mock_extract.assert_not_called()
    mock_get_engine.assert_not_called()


def test_pipeline_retries_after_temporary_database_failure(
    tmp_path, monkeypatch
):
    input_file = tmp_path / "customers.csv"

    records = [
        {
            "customer_id": "701",
            "customer_name": "Aarav",
            "city": "Delhi",
            "signup_source": "Website",
        }
    ]

    with input_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "customer_id",
                "customer_name",
                "city",
                "signup_source",
            ],
        )
        writer.writeheader()
        writer.writerows(records)

    monkeypatch.setattr(pipeline, "CSV_PATH", input_file)
    monkeypatch.setattr(extract_csv, "CSV_PATH", input_file)

    monkeypatch.setattr(save_rejected, "REJECTED_DIR", tmp_path)

    engine = MagicMock()
    connection = MagicMock()

    engine.begin.return_value.__enter__.return_value = connection
    connection.execute.side_effect = [
        OperationalError("INSERT", {}, Exception("Temporary failure")),
        MagicMock(rowcount=1),
    ]

    monkeypatch.setattr(pipeline, "get_engine", lambda: engine)

    with patch("src.ingestion.retry.time.sleep") as mock_sleep:
        pipeline.load_customers()

    assert connection.execute.call_count == 2
    assert mock_sleep.call_args_list == [call(1)]

    engine.dispose.assert_called_once()


def test_database_failure_logs_failed_status_not_loading_success(monkeypatch):
    engine = MagicMock()
    connection = MagicMock()
    engine.begin.return_value.__enter__.return_value = connection
    engine.dispose.side_effect = RuntimeError("Disposal failed")
    connection.execute.side_effect = IntegrityError(
        "INSERT",
        {},
        Exception("Constraint violation"),
    )
    mock_logger = MagicMock()

    monkeypatch.setattr(pipeline, "validate_csv_schema", lambda _: None)
    monkeypatch.setattr(pipeline, "extract_customers", lambda: [{"customer_id": 1}])
    monkeypatch.setattr(
        pipeline,
        "validate_customers",
        lambda records: (records, []),
    )
    monkeypatch.setattr(pipeline, "save_rejected_records", lambda *args: None)
    monkeypatch.setattr(pipeline, "get_engine", lambda: engine)
    monkeypatch.setattr(pipeline, "logger", mock_logger)

    with pytest.raises(IntegrityError):
        pipeline.load_customers()

    events = [
        call.kwargs.get("extra", {}).get("event")
        for call in mock_logger.info.call_args_list
    ]
    assert "database_loading_completed" not in events

    failure = mock_logger.exception.call_args.kwargs["extra"]
    assert failure["event"] == "pipeline_failed"
    assert failure["failure_stage"] == "database_loading"
    assert failure["status"] == "FAILED"
    engine.dispose.assert_called_once()
    assert any(
        call.kwargs.get("extra", {}).get("event")
        == "database_engine_disposal_failed"
        for call in mock_logger.exception.call_args_list
    )


def test_engine_disposal_failure_is_surfaced(monkeypatch):
    engine = MagicMock()
    connection = MagicMock()
    engine.begin.return_value.__enter__.return_value = connection
    connection.execute.return_value.rowcount = 1
    engine.dispose.side_effect = RuntimeError("Disposal failed")
    mock_logger = MagicMock()

    monkeypatch.setattr(pipeline, "logger", mock_logger)
    monkeypatch.setattr(pipeline, "validate_csv_schema", lambda _: None)
    monkeypatch.setattr(pipeline, "extract_customers", lambda: [{"customer_id": 1}])
    monkeypatch.setattr(
        pipeline,
        "validate_customers",
        lambda records: (records, []),
    )
    monkeypatch.setattr(pipeline, "save_rejected_records", lambda *args: None)
    monkeypatch.setattr(pipeline, "get_engine", lambda: engine)

    with pytest.raises(RuntimeError, match="Disposal failed"):
        pipeline.load_customers()

    events = [
        call.kwargs.get("extra", {}).get("event")
        for call in mock_logger.info.call_args_list
    ]
    assert "database_transaction_committed" in events
    assert "database_loading_completed" not in events
    assert any(
        call.kwargs.get("extra", {}).get("event") == "pipeline_failed"
        for call in mock_logger.exception.call_args_list
    )

    engine.dispose.assert_called_once()


def test_database_transaction_rolls_back_after_integrity_error():

    # Create an isolated in-memory SQLite database.
    engine = create_engine("sqlite:///:memory:")

    try:
        # Create a temporary customers table.
        with engine.begin() as connection:
            connection.execute(
                text("""
                    CREATE TABLE customers (
                        customer_id INTEGER PRIMARY KEY,
                        customer_name TEXT NOT NULL
                    )
                """)
            )

        # Attempt two inserts with the same primary key.
        with pytest.raises(IntegrityError):

            with engine.begin() as connection:

                # First insert succeeds inside the transaction.
                connection.execute(
                    text("""
                        INSERT INTO customers
                        (customer_id, customer_name)
                        VALUES (801, 'Aarav')
                    """)
                )

                # Second insert violates the primary key.
                connection.execute(
                    text("""
                        INSERT INTO customers
                        (customer_id, customer_name)
                        VALUES (801, 'Diya')
                    """)
                )

        # Check whether the failed transaction left any records.
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT COUNT(*) FROM customers")
            )

            customer_count = result.scalar_one()

        # Both inserts must be rolled back.
        assert customer_count == 0

    finally:
        engine.dispose()


def test_successful_pipeline_returns_structured_result(monkeypatch):
    engine = MagicMock()
    connection = MagicMock()

    engine.begin.return_value.__enter__.return_value = connection
    connection.execute.return_value.rowcount = 1

    monkeypatch.setattr(pipeline, "validate_csv_schema", lambda _: None)
    monkeypatch.setattr(
        pipeline,
        "extract_customers",
        lambda: [{"customer_id": 901}],
    )
    monkeypatch.setattr(
        pipeline,
        "validate_customers",
        lambda records: (records, []),
    )
    monkeypatch.setattr(
        pipeline,
        "save_rejected_records",
        lambda *args: None,
    )
    monkeypatch.setattr(pipeline, "get_engine", lambda: engine)
    monkeypatch.setattr(
        pipeline,
        "monitor_pipeline_health",
        lambda **kwargs: {
            "status": "HEALTHY",
            "rejection_rate_percent": 0,
            "alerts": [],
        },
    )
    monkeypatch.setattr(
        pipeline,
        "monitor_data_quality",
        lambda **kwargs: {},
    )

    result = pipeline.load_customers()

    assert result["status"] == "SUCCESS"
    assert result["run_id"].startswith("ETL-")
    assert result["records_extracted"] == 1
    assert result["valid_records"] == 1
    assert result["rejected_records"] == 0
    assert result["inserted_records"] == 1
    assert result["monitoring_status"] == "HEALTHY"
    assert result["alert_count"] == 0

    engine.dispose.assert_called_once()


def test_all_rejected_pipeline_returns_structured_result(
    monkeypatch,
):
    mock_get_engine = MagicMock()

    monkeypatch.setattr(pipeline, "validate_csv_schema", lambda _: None)
    monkeypatch.setattr(
        pipeline,
        "extract_customers",
        lambda: [{"customer_id": 901}],
    )
    monkeypatch.setattr(
        pipeline,
        "validate_customers",
        lambda records: ([], records),
    )
    monkeypatch.setattr(
        pipeline,
        "save_rejected_records",
        lambda *args: None,
    )
    monkeypatch.setattr(pipeline, "get_engine", mock_get_engine)
    monkeypatch.setattr(
        pipeline,
        "monitor_pipeline_health",
        lambda **kwargs: {
            "status": "HEALTHY",
            "rejection_rate_percent": 100,
            "alerts": [],
        },
    )
    monkeypatch.setattr(
        pipeline,
        "monitor_data_quality",
        lambda **kwargs: {},
    )

    result = pipeline.load_customers()

    assert result["status"] == "SUCCESS"
    assert result["records_extracted"] == 1
    assert result["valid_records"] == 0
    assert result["rejected_records"] == 1
    assert result["inserted_records"] == 0

    mock_get_engine.assert_not_called()
