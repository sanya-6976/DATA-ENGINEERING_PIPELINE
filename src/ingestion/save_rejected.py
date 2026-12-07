import csv
import os
import re
import tempfile
import uuid

from pathlib import Path

from src.config import settings


REJECTED_DIR = settings.REJECTED_DIR

FIELDNAMES = [
    "row",
    "customer_id",
    "customer_name",
    "city",
    "signup_source",
    "email",
    "errors",
]


def save_rejected_records(rejected_records, run_id=None):
    """
    Save rejected records to a unique CSV report.

    Each execution gets its own report, preventing previous
    rejection reports from being overwritten.
    """

    rejected_records = list(rejected_records)
    if not rejected_records:
        print("No rejected records to save.")
        return None

    if run_id is None:
        run_id = f"MANUAL-{uuid.uuid4().hex[:12]}"

    if not isinstance(run_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]+", run_id
    ):
        raise ValueError("Invalid run_id.")

    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    rejected_file = (
        REJECTED_DIR / f"rejected_customers_{run_id}.csv"
    )

    temporary_file = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            newline="",
            encoding="utf-8",
            dir=REJECTED_DIR,
            prefix=".rejected_",
            suffix=".tmp",
            delete=False,
        ) as file:

            temporary_file = Path(file.name)

            writer = csv.DictWriter(
                file,
                fieldnames=FIELDNAMES,
            )

            writer.writeheader()

            for item in rejected_records:
                record = item["record"]

                writer.writerow({
                    "row": item["row"],
                    "customer_id": record.get("customer_id", ""),
                    "customer_name": record.get("customer_name", ""),
                    "city": record.get("city", ""),
                    "signup_source": record.get("signup_source", ""),
                    "email": record.get("email", ""),
                    "errors": "; ".join(item["errors"]),
                })

            file.flush()
            os.fsync(file.fileno())

        os.link(temporary_file, rejected_file)

    finally:
        if temporary_file is not None:
            temporary_file.unlink(missing_ok=True)

    print(f"Rejected records saved: {len(rejected_records)}")
    print(f"Output file: {rejected_file}")

    return rejected_file


if __name__ == "__main__":
    sample_rejected_records = [
        {
            "row": 8,
            "record": {
                "customer_id": "abc",
                "customer_name": "Rohan Test",
                "city": "Noida",
                "signup_source": "Referral",
            },
            "errors": ["Invalid customer_id"],
        },
        {
            "row": 9,
            "record": {
                "customer_id": "108",
                "customer_name": "",
                "city": "Kolkata",
                "signup_source": "Website",
            },
            "errors": ["Customer name is empty"],
        },
        {
            "row": 10,
            "record": {
                "customer_id": "109",
                "customer_name": "Neha Test",
                "city": "",
                "signup_source": "Advertisement",
            },
            "errors": ["City is empty"],
        },
    ]

    save_rejected_records(sample_rejected_records)