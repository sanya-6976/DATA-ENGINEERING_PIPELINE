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

    for row_number , record in enumerate(records , start = 2):

        # Work on a copy of the original record.
        record = dict(record)

        errors = []

        #check required columns:- 

        missing_columns = REQUIRED_COLUMNS - record.keys()

        if missing_columns:
            errors.append(
                f"Missiing columns; {missing_columns}"
            )
        if errors:
            rejected_records.append({
                "row": row_number , 
                "record": record , 
                "errors" : errors
            })
            continue

        # validate customer id :-  
        try:
            record["customer_id"] = int(
                record["customer_id"]
            )
        except (ValueError , TypeError):
             errors.append("Invalid customer_id")

        # alidate cusomer name 
        if not (record.get("customer_name") or "").strip():
            errors.append("Customer name is empty")

        # validate city 
        if not (record.get("city") or "").strip():
            errors.append("City is empty")

        # Step 5: Normalize optional email.
        email = record.get("email")

        if email is None or not email.strip():
            record["email"] = None
        else:
            record["email"] = email.strip()

        # Separate valid and invalid records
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

    valid , rejected = validate_customers(records)

    print(f"Total extracted: {len(records)}")
    print(f"Valid records: {len(valid)}")
    print(f"Rejected records: {len(rejected)}")

    print("\nValidated records:")

    for record in valid:
        print(record)

    print("\nRejected records:")

    for record in rejected:
        print(record)


