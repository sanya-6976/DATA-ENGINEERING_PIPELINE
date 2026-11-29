import csv
from pathlib import Path

from src.ingestion.logger_config import get_logger


# Initialize logger
logger = get_logger()


# CSV file location
CSV_PATH = Path("data/raw/customers_test.csv")


def extract_customers():
    """
    Extract customer records from a CSV file.

    Returns:
        list: A list of customer records as dictionaries.

    Raises:
        FileNotFoundError: If the CSV file does not exist.
        PermissionError: If the file cannot be accessed.
        OSError: If another file-reading error occurs.
    """

    logger.info("Starting CSV extraction.")
    logger.info("CSV file location: %s", CSV_PATH)

    try:
        with CSV_PATH.open(
            mode="r",
            encoding="utf-8",
            newline="",
        ) as file:

            reader = csv.DictReader(file)

            records = list(reader)

        logger.info(
            "CSV extraction successful. Records extracted: %s",
            len(records),
        )

        return records

    except FileNotFoundError:
        logger.exception(
            "CSV file not found: %s",
            CSV_PATH,
        )
        raise

    except PermissionError:
        logger.exception(
            "Permission denied while reading CSV: %s",
            CSV_PATH,
        )
        raise

    except OSError:
        logger.exception(
            "Unable to read CSV file: %s",
            CSV_PATH,
        )
        raise


if __name__ == "__main__":

    try:
        extracted_records = extract_customers()

        print("\n========== EXTRACTION REPORT ==========")
        print(f"Total extracted records: {len(extracted_records)}")

        for record in extracted_records:
            print(record)

        print("=======================================")

    except (FileNotFoundError, PermissionError, OSError):
        print("\nCSV extraction failed. Check the log file for details.")
        raise