
import json
import logging
from datetime import datetime, timezone

from src.config import settings


# Use the logging paths defined in the application settings.
LOG_DIR = settings.LOG_DIR
LOG_FILE = settings.LOG_FILE
JSON_LOG_FILE = settings.JSON_LOG_FILE


# Identify standard Python logging fields.
STANDARD_LOG_RECORD_FIELDS = (
    set(logging.makeLogRecord({}).__dict__)
    | {"message", "asctime"}
)


class JsonFormatter(logging.Formatter):
    """
    Convert each logging event into a JSON object.
    """

    def format(self, record):

        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add custom fields supplied through extra={}.
        for key, value in record.__dict__.items():

            if (
                key not in STANDARD_LOG_RECORD_FIELDS
                and not key.startswith("_")
            ):
                log_data[key] = value

        # Include the full traceback if an exception occurred.
        if record.exc_info:
            log_data["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(
            log_data,
            ensure_ascii=False,
            default=str,
        )


def _has_handler_role(logger, role):
    """
    Check whether this logger already has a handler for a given role.
    """

    return any(
        getattr(handler, "_etl_handler_role", None) == role
        for handler in logger.handlers
    )


def get_logger(name="etl_pipeline"):
    """
    Configure and return the application logger.

    Required handlers are added individually, so unrelated handlers
    do not prevent the logging system from being configured.
    """

    # Create directories only when logging is initialized.
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    JSON_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    text_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    )

    json_formatter = JsonFormatter()

    # Readable text file handler.
    if not _has_handler_role(logger, "text_file"):

        file_handler = logging.FileHandler(
            LOG_FILE,
            encoding="utf-8",
        )

        file_handler.setFormatter(text_formatter)
        file_handler._etl_handler_role = "text_file"

        logger.addHandler(file_handler)

    # Console handler.
    if not _has_handler_role(logger, "console"):

        console_handler = logging.StreamHandler()

        console_handler.setFormatter(text_formatter)
        console_handler._etl_handler_role = "console"

        logger.addHandler(console_handler)

    # Structured JSONL file handler.
    if not _has_handler_role(logger, "json_file"):

        json_file_handler = logging.FileHandler(
            JSON_LOG_FILE,
            encoding="utf-8",
        )

        json_file_handler.setFormatter(json_formatter)
        json_file_handler._etl_handler_role = "json_file"

        logger.addHandler(json_file_handler)

    return logger


if __name__ == "__main__":

    logger = get_logger()

    logger.info(
        "Logging system initialized successfully.",
        extra={
            "event": "logging_initialized",
            "component": "logger_config",
        },
    )

    logger.warning(
        "This is a sample warning.",
        extra={
            "event": "sample_warning",
        },
    )

    logger.error(
        "This is a sample error.",
        extra={
            "event": "sample_error",
        },
    )
