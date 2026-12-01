
import csv

from src.ingestion.save_rejected import save_rejected_records


def test_rejected_records_are_saved_with_email(tmp_path, monkeypatch):
    rejected_file = tmp_path / "rejected_customers.csv"

    monkeypatch.setattr(
        "src.ingestion.save_rejected.REJECTED_DIR",
        tmp_path,
    )
    monkeypatch.setattr(
        "src.ingestion.save_rejected.REJECTED_FILE",
        rejected_file,
    )

    rejected_records = [
        {
            "row": 2,
            "record": {
                "customer_id": 301,
                "customer_name": "Aarav",
                "city": "Delhi",
                "signup_source": "Website",
                "email": "aarav@example.com",
            },
            "errors": ["Duplicate customer_id: 301"],
        },
        {
            "row": 3,
            "record": {
                "customer_id": 301,
                "customer_name": "Diya",
                "city": "Mumbai",
                "signup_source": "Referral",
                "email": "diya@example.com",
            },
            "errors": ["Duplicate customer_id: 301"],
        },
    ]

    save_rejected_records(rejected_records)

    assert rejected_file.exists()

    with rejected_file.open(
        mode="r",
        newline="",
        encoding="utf-8",
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2
    assert rows[0]["customer_id"] == "301"
    assert rows[0]["email"] == "aarav@example.com"
    assert rows[1]["email"] == "diya@example.com"

    assert "Duplicate customer_id: 301" in rows[0]["errors"]
    assert "Duplicate customer_id: 301" in rows[1]["errors"]


def test_empty_rejected_records_do_not_create_file(tmp_path, monkeypatch):
    rejected_file = tmp_path / "rejected_customers.csv"

    monkeypatch.setattr(
        "src.ingestion.save_rejected.REJECTED_FILE",
        rejected_file,
    )

    save_rejected_records([])

    assert not rejected_file.exists()
