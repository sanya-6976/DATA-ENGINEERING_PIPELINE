

from collections import Counter

from src.ingestion.extract_csv import extract_customers


REQUIRED_COLUMNS = {
    "customer_id",
    "customer_name",
    "city",
    "signup_source",
}


def validate_customers(records):
    valid_records = []
    rejected_records = []

    # PASS 1: Count normalized customer IDs.
    customer_ids = []

    for record in records:
        try:
            customer_ids.append(int(record["customer_id"]))
        except (ValueError, TypeError, KeyError):
            continue

    id_counts = Counter(customer_ids)

    # PASS 2: Validate every record.
    for row_number, original_record in enumerate(records, start=2):
        record = dict(original_record)
        errors = []

        # Check required columns.
        missing_columns = REQUIRED_COLUMNS - record.keys()

        if missing_columns:
            errors.append(f"Missing columns: {missing_columns}")

        # Validate customer ID.
        try:
            customer_id = int(record["customer_id"])
            record["customer_id"] = customer_id

            if customer_id <= 0:
                errors.append("customer_id must be positive")

            if id_counts[customer_id] > 1:
                errors.append(f"Duplicate customer_id: {customer_id}")

        except (ValueError, TypeError, KeyError):
            errors.append("Invalid customer_id")

        # Validate customer name.
        customer_name = record.get("customer_name")

        if not isinstance(customer_name, str) or not customer_name.strip():
            errors.append("Customer name is empty")
        else:
            record["customer_name"] = customer_name.strip()

        # Validate city.
        city = record.get("city")

        if not isinstance(city, str) or not city.strip():
            errors.append("City is empty")
        else:
            record["city"] = city.strip()

        # Validate signup source.
        signup_source = record.get("signup_source")

        if not isinstance(signup_source, str) or not signup_source.strip():
            errors.append("Signup source is empty")
        else:
            record["signup_source"] = signup_source.strip()

        # Validate optional email.
        email = record.get("email")

        if email is None or email == "":
            record["email"] = None
        elif not isinstance(email, str):
            errors.append("Invalid email")
        elif not email.strip():
            record["email"] = None
        else:
            record["email"] = email.strip()

        # Separate valid and rejected records.
        if errors:
            rejected_records.append({
                "row": row_number,
                "record": record,
                "errors": errors,
            })
        else:
            valid_records.append(record)

    return valid_records, rejected_records


if __name__ == "__main__":
    records = extract_customers()

    valid, rejected = validate_customers(records)

    print(f"Total extracted: {len(records)}")
    print(f"Valid records: {len(valid)}")
    print(f"Rejected records: {len(rejected)}")

    print("\nValidated records:")

    for record in valid:
        print(record)

    print("\nRejected records:")

    for record in rejected:
        print(record)
Get-Content .\data\raw\customers_with_email.csv -TotalCount 3
