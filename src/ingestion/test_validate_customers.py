from src.ingestion.validate_customers import validate_customers


def make_record(customer_id, customer_name="Aarav", city="Delhi"):
    return {
        "customer_id": customer_id,
        "customer_name": customer_name,
        "city": city,
        "signup_source": "Website",
    }


def test_unique_customer_ids_are_valid():
    records = [
        make_record("301"),
        make_record("302"),
    ]

    valid, rejected = validate_customers(records)

    assert len(valid) == 2
    assert len(rejected) == 0


def test_all_records_with_duplicate_ids_are_rejected():
    records = [
        make_record("301", "Aarav"),
        make_record("301", "Diya"),
    ]

    valid, rejected = validate_customers(records)

    assert len(valid) == 0
    assert len(rejected) == 2


def test_all_three_records_with_same_id_are_rejected():
    records = [
        make_record("301", "Aarav"),
        make_record("301", "Diya"),
        make_record("301", "Rohan"),
    ]

    valid, rejected = validate_customers(records)

    assert len(valid) == 0
    assert len(rejected) == 3


def test_duplicate_records_keep_their_other_validation_errors():
    records = [
        make_record("301", "Aarav"),
        make_record("301", ""),
    ]

    valid, rejected = validate_customers(records)

    assert len(valid) == 0
    assert len(rejected) == 2

    assert any(
        "Customer name is empty" in error
        for error in rejected[1]["errors"]
    )


def test_ids_with_different_string_formats_are_duplicates():
    records = [
        make_record("301"),
        make_record("0301"),
    ]

    valid, rejected = validate_customers(records)

    assert len(valid) == 0
    assert len(rejected) == 2


def test_non_numeric_customer_id_is_rejected():
    records = [
        make_record("abc"),
    ]

    valid, rejected = validate_customers(records)

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "Invalid customer_id" in rejected[0]["errors"]

def test_empty_signup_source_is_rejected():
    record = make_record(401)
    record["signup_source"] = "   "

    valid, rejected = validate_customers([record])

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "Signup source is empty" in rejected[0]["errors"]


def test_non_string_email_is_rejected():
    record = make_record(402)
    record["email"] = 12345

    valid, rejected = validate_customers([record])

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "Invalid email" in rejected[0]["errors"]


def test_non_positive_customer_id_is_rejected():
    record = make_record(0)

    valid, rejected = validate_customers([record])

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "customer_id must be positive" in rejected[0]["errors"]


def test_duplicate_id_is_detected_even_when_another_column_is_missing():
    first = make_record(403)
    second = make_record(403)
    del second["city"]

    valid, rejected = validate_customers([first, second])

    assert len(valid) == 0
    assert len(rejected) == 2

    for item in rejected:
        assert "Duplicate customer_id: 403" in item["errors"]