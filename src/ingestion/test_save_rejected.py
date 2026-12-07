
import csv
import pytest

from src.ingestion.save_rejected import save_rejected_records


def test_rejected_records_are_saved_with_email(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "src.ingestion.save_rejected.REJECTED_DIR",
        tmp_path,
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

    rejected_file = save_rejected_records(
        rejected_records,
        run_id="ETL-TEST-001",
    )

    assert rejected_file.exists()
    assert rejected_file.name == "rejected_customers_ETL-TEST-001.csv"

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
    monkeypatch.setattr(
        "src.ingestion.save_rejected.REJECTED_DIR",
        tmp_path,
    )

    assert save_rejected_records([]) is None

    assert list(tmp_path.iterdir()) == []


def test_existing_rejection_report_is_never_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "src.ingestion.save_rejected.REJECTED_DIR",
        tmp_path,
    )
    existing_file = tmp_path / "rejected_customers_ETL-EXISTING.csv"
    existing_file.write_text("original report", encoding="utf-8")

    rejected_records = [
        {
            "row": 2,
            "record": {"customer_id": "301"},
            "errors": ["Invalid customer_id"],
        }
    ]

    with pytest.raises(FileExistsError):
        save_rejected_records(rejected_records, run_id="ETL-EXISTING")

    assert existing_file.read_text(encoding="utf-8") == "original report"
    assert list(tmp_path.glob("*.tmp")) == []


def test_invalid_run_id_is_rejected_before_file_creation(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "src.ingestion.save_rejected.REJECTED_DIR",
        tmp_path,
    )

    with pytest.raises(ValueError, match="Invalid run_id"):
        save_rejected_records(
            [{"row": 2, "record": {}, "errors": ["invalid"]}],
            run_id="../unsafe",
        )

    assert list(tmp_path.iterdir()) == []
