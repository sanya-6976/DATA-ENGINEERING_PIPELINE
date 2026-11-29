import time 

from sqlalchemy.exc import OperationalError 

from src.ingestion.logger_config import get_logger

logger = get_logger()

def execute_with_retry(
        operation, 
        max_attempts=3, 
        base_delays=1,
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
    for attempt in range(1 , max_attempts+1):

        try:
            logger.info(
               "Database operation attempt %s of %s.",
                attempt,
                max_attempts, 
            )
            result = operation()

            logger.info(
                "Database operation succeeded on attempt %s.",
                attempt,
            )

            return result
        except OperationalError:

            if attempt == max_attempts:

                logger.exception(
                    "Database operation failed after %s attempts.",
                    max_attempts,
                )

                raise

            delay = base_delay * (2 ** (attempt - 1))

            logger.warning(
                "Database operation failed on attempt %s. "
                "Retrying after %s seconds.",
                attempt,
                delay,
            )

            time.sleep(delay)