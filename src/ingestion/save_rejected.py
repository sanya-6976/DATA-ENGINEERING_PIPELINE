import csv
from src.config import settings

REJECTED_DIR = settings.REJECTED_DIR
REJECTED_FILE = REJECTED_DIR / "rejected_customers.csv"

FIELDNAMES = [
    "row",
    "customer_id",
    "customer_name",
    "city",
    "signup_source",
    "email",
    "errors",
]


def save_rejected_records(rejected_records):
    if not rejected_records:
        print("No rejected records to save.")
        return

    # Create the rejected directory if it doesn't exist.
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    # Write rejected records to CSV.
    with REJECTED_FILE.open(
        mode="w",
        newline="",
        encoding="utf-8",
    ) as file:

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

    print(f"Rejected records saved: {len(rejected_records)}")
    print(f"Output file: {REJECTED_FILE}")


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