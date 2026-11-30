import csv
from pathlib import Path
from src.ingestion.logger_config import get_logger
logger = get_logger()

REQUIRED_COLUMNS = [
    "customer_id",
    "customer_name",
    "city",
    "signup_source",
]

OPTIONAL_COLUMNS = [
    "email",
]

def validate_schema(actual_columns):
    """
    Validate the structure of an incoming dataset.

    Args:
        actual_columns: Column names detected in the input dataset.

    Returns:
        bool: True if the schema is valid.

    Raises:
        ValueError: If required columns are missing or unexpected
                    columns are present.
    """

    logger.info("Starting schema validation.")

    missing_columns = [
        column 
        for column in REQUIRED_COLUMNS
        if column not in actual_columns
    ]

    unexpected_columns = [
        column 
        for column in actual_columns 
        if column not in REQUIRED_COLUMNS
        and column not in OPTIONAL_COLUMNS
    ]

    present_optional_columns = [
        column 
        for column in OPTIONAL_COLUMNS
        if column in actual_columns
    ]

    if missing_columns or unexpected_columns:

        logger.error(
            "Schema validation failed. Missing columns: %s. "
            "Unexpected columns: %s.",
            missing_columns,
            unexpected_columns,
        )

        raise ValueError(
            f"Schema mismatch. "
            f"Missing columns: {missing_columns}. "
            f"Unexpected columns: {unexpected_columns}."
        )

    logger.info("Schema validation successful. Optional columns present: %s.",
        present_optional_columns,)

    return True


def validate_csv_schema(csv_path):
    """
    Read CSV headers and validate the dataset schema.

    Args:
        csv_path: Path to the input CSV file.

    Returns:
        bool: True if the CSV schema is valid.
    """

    csv_path = Path(csv_path)

    logger.info("Reading CSV schema from: %s", csv_path)

    try:
        with csv_path.open(
            mode="r",
            encoding="utf-8",
            newline="",
        ) as file:

            reader = csv.DictReader(file)

            actual_columns = reader.fieldnames

            if actual_columns is None:
                raise ValueError(
                    "CSV file is empty or has no header."
                )

            logger.info(
                "CSV columns detected: %s",
                actual_columns,
            )

            return validate_schema(actual_columns)

    except FileNotFoundError:
        logger.exception(
            "CSV file not found during schema validation: %s",
            csv_path,
        )
        raise

    except PermissionError:
        logger.exception(
            "Permission denied while reading CSV schema: %s",
            csv_path,
        )
        raise



if __name__ == "__main__":

    try:
        result = validate_schema(REQUIRED_COLUMNS)

        print("\n========== SCHEMA VALIDATION REPORT ==========")
        print(f"Required columns: {REQUIRED_COLUMNS}")
        print(f"Optional columns: {OPTIONAL_COLUMNS}")
        print(f"Schema valid: {result}")
        print("==============================================")

    except ValueError as error:
        print(f"Schema validation failed: {error}")