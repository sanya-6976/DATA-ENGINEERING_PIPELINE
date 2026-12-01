
from unittest.mock import Mock, call, patch

import pytest
from sqlalchemy.exc import OperationalError

from src.ingestion.retry import execute_with_retry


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
