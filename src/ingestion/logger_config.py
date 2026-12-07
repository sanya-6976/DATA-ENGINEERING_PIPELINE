import json
import logging
from datetime import datetime, timezone

from src.config import settings


# Create a directory for log files.
LOG_DIR = settings.LOG_DIR
LOG_FILE = settings.LOG_FILE
JSON_LOG_FILE = settings.JSON_LOG_FILE
# Ensure the logging directory exists.
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Existing readable log file.
LOG_FILE = LOG_DIR / "etl_pipeline.log"

# New structured log file.
JSON_LOG_FILE = LOG_DIR / "etl_pipeline.jsonl"


# Identify standard Python logging fields.
# We will exclude these when collecting custom fields.
STANDARD_LOG_RECORD_FIELDS = (
    set(logging.makeLogRecord({}).__dict__)
    | {"message", "asctime"}
)


class JsonFormatter(logging.Formatter):
    """
    Convert each logging event into a JSON object.
    """

    def format(self, record):

        # Basic information available in every log record.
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

        # Convert the dictionary into a JSON string.
        return json.dumps(
            log_data,
            ensure_ascii=False,
            default=str
        )


def get_logger(name="etl_pipeline"):

    logger = logging.getLogger(name)

    # Set the minimum logging level.
    logger.setLevel(logging.INFO)

    # Prevent duplicate handlers.
    if not logger.handlers:

        # Existing readable text format.
        text_formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        )

        # New JSON format.
        json_formatter = JsonFormatter()

        # Save readable logs to the existing file.
        file_handler = logging.FileHandler(
            LOG_FILE,
            encoding="utf-8"
        )

        # Display readable logs in the terminal.
        console_handler = logging.StreamHandler()

        # Save structured logs to a separate JSONL file.
        json_file_handler = logging.FileHandler(
            JSON_LOG_FILE,
            encoding="utf-8"
        )

        # Apply the correct formatter to each handler.
        file_handler.setFormatter(text_formatter)
        console_handler.setFormatter(text_formatter)
        json_file_handler.setFormatter(json_formatter)

        # Attach all three handlers to the logger.
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        logger.addHandler(json_file_handler)

    # Prevent messages from propagating to the root logger.
    logger.propagate = False

    return logger


if __name__ == "__main__":

    logger = get_logger()

    logger.info(
        "Logging system initialized successfully.",
        extra={
            "event": "logging_initialized",
            "component": "logger_config"
        }
    )

    logger.warning(
        "This is a sample warning.",
        extra={
            "event": "sample_warning"
        }
    )

    logger.error(
        "This is a sample error.",
        extra={
            "event": "sample_error"
        }
    )