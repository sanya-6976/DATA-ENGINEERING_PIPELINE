

import math
import time

from sqlalchemy.exc import OperationalError

from src.ingestion.logger_config import get_logger

logger = get_logger()


def execute_with_retry(
    operation,
    max_attempts=3,
    base_delay=1,
    run_id=None,
):
    """
    Execute a database operation with retry support.

    Args:
        operation: Function representing the database operation.
        max_attempts: Maximum number of attempts.
        base_delay: Initial waiting time in seconds.

    Returns:
        Result returned by the operation.

    Raises:
        OperationalError: If all attempts fail.
    """

    if not callable(operation):
        raise ValueError("operation must be callable.")

    if (
        not isinstance(max_attempts, int)
        or isinstance(max_attempts, bool)
        or max_attempts < 1
    ):
        raise ValueError("max_attempts must be a positive integer.")

    try:
        valid_base_delay = (
            isinstance(base_delay, (int, float))
            and not isinstance(base_delay, bool)
            and math.isfinite(base_delay)
            and base_delay >= 0
        )
    except OverflowError:
        valid_base_delay = False

    if not valid_base_delay:
        raise ValueError("base_delay must be a finite non-negative number.")

    for attempt in range(1, max_attempts + 1):

        try:
            logger.info(
                "Database operation attempt %s of %s.",
                attempt,
                max_attempts,
                extra={
                    "event": "database_operation_attempt",
                    "attempt": attempt,
                    "max_attempts": max_attempts,
                    "run_id": run_id,
                },
            )

            result = operation()

            logger.info(
                "Database operation succeeded on attempt %s.",
                attempt,
                extra={
                    "event": "database_operation_succeeded",
                    "attempt": attempt,
                    "max_attempts": max_attempts,
                    "run_id": run_id,
                },
            )

            return result

        except OperationalError as error:

            if attempt == max_attempts:

                logger.error(
                    "Database operation failed after %s attempts.",
                    max_attempts,
                    extra={
                        "event": "database_operation_failed",
                        "attempt": attempt,
                        "max_attempts": max_attempts,
                        "failure_type": type(error).__name__,
                        "run_id": run_id,
                    },
                )

                raise

            delay = base_delay * (2 ** (attempt - 1))

            logger.warning(
                "Database operation failed on attempt %s. "
                "Retrying after %s seconds.",
                attempt,
                delay,
                extra={
                    "event": "database_operation_retry",
                    "attempt": attempt,
                    "max_attempts": max_attempts,
                    "retry_delay_seconds": delay,
                    "failure_type": type(error).__name__,
                    "run_id": run_id,
                },
            )

            time.sleep(delay)
