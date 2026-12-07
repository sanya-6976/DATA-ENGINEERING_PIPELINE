import csv
import io
import pytest
import json
import logging
from datetime import datetime

from sqlalchemy.exc import (
    IntegrityError,
    OperationalError,
    SQLAlchemyError,
)

from src.ingestion.load_customers import classify_exception
from src.ingestion.logger_config import JsonFormatter


@pytest.mark.parametrize(
    "error, failure_stage, expected",
    [
        (
            FileNotFoundError("CSV file missing"),
            "extraction",
            "FILE_NOT_FOUND",
        ),
        (
            PermissionError("Access denied"),
            "extraction",
            "PERMISSION_ERROR",
        ),
        (
            UnicodeDecodeError(
                "utf-8", b"\xff", 0, 1, "invalid start byte"
            ),
            "extraction",
            "ENCODING_ERROR",
        ),
        (
            csv.Error("Invalid CSV"),
            "extraction",
            "CSV_ERROR",
        ),
        (
            OSError("Disk unavailable"),
            "rejected_record_saving",
            "FILESYSTEM_ERROR",
        ),
        (
            IntegrityError("INSERT", {}, Exception("Constraint violation")),
            "database_loading",
            "DATABASE_INTEGRITY_ERROR",
        ),
        (
            OperationalError("SELECT", {}, Exception("Database unavailable")),
            "database_loading",
            "DATABASE_CONNECTION_ERROR",
        ),
        (
            SQLAlchemyError("Database error"),
            "database_loading",
            "DATABASE_ERROR",
        ),
        (
            ValueError("Invalid schema"),
            "schema_validation",
            "SCHEMA_ERROR",
        ),
        (
            KeyError("POSTGRES_USER"),
            "database_loading",
            "CONFIGURATION_ERROR",
        ),
        (
            ValueError("Invalid database port"),
            "database_loading",
            "CONFIGURATION_ERROR",
        ),
        (
            ValueError("Unexpected value"),
            "extraction",
            "UNEXPECTED_ERROR",
        ),
        (
            RuntimeError("Unexpected failure"),
            "record_validation",
            "UNEXPECTED_ERROR",
        ),
    ],
)
def test_classify_exception(error, failure_stage, expected):
    result = classify_exception(error, failure_stage)

    assert result == expected

def test_pipeline_failure_event_json_logging():

    # Create an in-memory stream instead of modifying log files.
    log_stream = io.StringIO()

    # Create an isolated test logger.
    test_logger = logging.getLogger("test_pipeline_failure")
    test_logger.setLevel(logging.ERROR)
    test_logger.propagate = False

    # Attach a handler using our actual JSON formatter.
    handler = logging.StreamHandler(log_stream)
    handler.setFormatter(JsonFormatter())
    test_logger.addHandler(handler)

    try:
        # Simulate a controlled schema validation failure.
        try:
            raise ValueError("Invalid schema")
        except ValueError as error:

            failure_stage = "schema_validation"
            failure_type = classify_exception(
                error,
                failure_stage
            )

            test_logger.exception(
                "ETL pipeline failed.",
                extra={
                    "event": "pipeline_failed",
                    "run_id": "ETL-TEST-123456",
                    "failure_stage": failure_stage,
                    "failure_type": failure_type,
                    "status": "FAILED",
                }
            )

    finally:
        # Clean up the temporary logging handler.
        test_logger.removeHandler(handler)
        handler.close()

    # Convert the generated JSON string into a Python dictionary.
    log_data = json.loads(log_stream.getvalue())

    # Verify all important structured logging fields.
    assert datetime.fromisoformat(
        log_data["timestamp"].replace("Z", "+00:00")
    ).utcoffset().total_seconds() == 0
    assert log_data["event"] == "pipeline_failed"
    assert log_data["run_id"] == "ETL-TEST-123456"
    assert log_data["failure_stage"] == "schema_validation"
    assert log_data["failure_type"] == "SCHEMA_ERROR"
    assert log_data["status"] == "FAILED"

    # Verify that the original traceback was preserved.
    assert "ValueError: Invalid schema" in log_data["exception"]
