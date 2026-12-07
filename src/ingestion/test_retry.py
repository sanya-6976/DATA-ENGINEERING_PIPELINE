
from unittest.mock import Mock, call, patch

import pytest
import logging
from sqlalchemy.exc import OperationalError

from src.ingestion.retry import execute_with_retry , logger


def test_retry_succeeds_on_first_attempt():
    operation = Mock(return_value="SUCCESS")

    result = execute_with_retry(
        operation=operation,
        max_attempts=3,
        base_delay=0,
    )

    assert result == "SUCCESS"
    assert operation.call_count == 1


def test_retry_succeeds_after_temporary_failures():
    operation = Mock(
        side_effect=[
            OperationalError("SELECT 1", {}, Exception("Temporary failure")),
            OperationalError("SELECT 1", {}, Exception("Temporary failure")),
            "SUCCESS",
        ]
    )

    with patch("src.ingestion.retry.time.sleep") as mock_sleep:
        result = execute_with_retry(
            operation=operation,
            max_attempts=3,
            base_delay=1,
        )

    assert result == "SUCCESS"
    assert operation.call_count == 3
    assert mock_sleep.call_args_list == [
        call(1),
        call(2),
    ]


def test_retry_raises_after_all_attempts_fail():
    operation = Mock(
        side_effect=OperationalError(
            "SELECT 1",
            {},
            Exception("Database unavailable"),
        )
    )

    with patch("src.ingestion.retry.time.sleep") as mock_sleep:
        with pytest.raises(OperationalError):
            execute_with_retry(
                operation=operation,
                max_attempts=3,
                base_delay=1,
            )

    assert operation.call_count == 3
    assert mock_sleep.call_args_list == [
        call(1),
        call(2),
    ]


def test_retry_does_not_retry_unexpected_exceptions():
    operation = Mock(
        side_effect=ValueError("Unexpected error")
    )

    with patch("src.ingestion.retry.time.sleep") as mock_sleep:
        with pytest.raises(ValueError, match="Unexpected error"):
            execute_with_retry(
                operation=operation,
                max_attempts=3,
                base_delay=1,
            )

    assert operation.call_count == 1
    mock_sleep.assert_not_called()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_attempts": 0},
        {"max_attempts": True},
        {"base_delay": -1},
        {"base_delay": float("nan")},
        {"base_delay": float("inf")},
        {"base_delay": 10**1000},
        {"operation": None},
    ],
)
def test_retry_rejects_invalid_configuration(kwargs):
    options = {
        "operation": Mock(return_value="SUCCESS"),
        "max_attempts": 3,
        "base_delay": 0,
    }
    options.update(kwargs)

    with pytest.raises(ValueError):
        execute_with_retry(**options)


def test_retry_logs_run_id_and_attempt_metadata(monkeypatch):
    mock_logger = Mock()
    monkeypatch.setattr("src.ingestion.retry.logger", mock_logger)
    operation = Mock(
        side_effect=[
            OperationalError("SELECT 1", {}, Exception("Temporary failure")),
            "SUCCESS",
        ]
    )

    with patch("src.ingestion.retry.time.sleep"):
        assert execute_with_retry(
            operation,
            base_delay=0,
            run_id="ETL-TEST-123",
        ) == "SUCCESS"

    retry_extra = mock_logger.warning.call_args.kwargs["extra"]
    assert retry_extra["event"] == "database_operation_retry"
    assert retry_extra["attempt"] == 1
    assert retry_extra["max_attempts"] == 3
    assert retry_extra["run_id"] == "ETL-TEST-123"


def test_retry_exhaustion_logs_error_without_traceback():

    captured_records = []

    # Temporary handler to capture actual log records.
    class CaptureHandler(logging.Handler):

        def emit(self, record):
            captured_records.append(record)

    handler = CaptureHandler()
    logger.addHandler(handler)

    operation = Mock(
        side_effect=OperationalError(
            "SELECT 1",
            {},
            Exception("Database unavailable"),
        )
    )

    try:
        with patch("src.ingestion.retry.time.sleep"):

            with pytest.raises(OperationalError):
                execute_with_retry(
                    operation=operation,
                    max_attempts=3,
                    base_delay=1,
                )

    finally:
        logger.removeHandler(handler)
        handler.close()

    # Find the final retry-exhaustion log.
    failure_records = [
        record
        for record in captured_records
        if record.getMessage().startswith(
            "Database operation failed after"
        )
    ]

    assert len(failure_records) == 1

    failure_record = failure_records[0]

    # Verify error logging without a duplicate traceback.
    assert failure_record.levelno == logging.ERROR
    assert failure_record.exc_info is None