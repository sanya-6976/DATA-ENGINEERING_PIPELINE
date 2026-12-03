from src.ingestion.monitoring import monitor_data_quality

from unittest.mock import Mock

def test_data_quality_metrics_for_sample_dataset():

    records = [
        {
            "customer_id": "201",
            "customer_name": "Aarav Test",
            "city": "Delhi",
            "signup_source": "Website"
        },
        {
            "customer_id": "abc",
            "customer_name": "Rohan Test",
            "city": "Noida",
            "signup_source": "Referral"
        },
        {
            "customer_id": "203",
            "customer_name": "",
            "city": "Kolkata",
            "signup_source": "Website"
        },
        {
            "customer_id": "204",
            "customer_name": "Neha Test",
            "city": "",
            "signup_source": "Advertisement"
        },
        {
            "customer_id": "205",
            "customer_name": "Diya Test",
            "city": "Jaipur",
            "signup_source": "Social Media"
        }
    ]

    rejected_records = [
        {"errors": ["Invalid customer_id"]},
        {"errors": ["Customer name is empty"]},
        {"errors": ["City is empty"]}
    ]

    result = monitor_data_quality(records, rejected_records)

    assert result["total_records"] == 5
    assert result["invalid_customer_id_count"] == 1
    assert result["missing_customer_name_count"] == 1
    assert result["missing_city_count"] == 1
    assert result["missing_signup_source_count"] == 0
    assert result["duplicate_customer_id_count"] == 0
    assert result["missing_optional_email_count"] == 5


def test_data_quality_detects_duplicate_customer_ids():

    records = [
        {"customer_id": "101", "email": "a@example.com"},
        {"customer_id": "101", "email": "b@example.com"}
    ]

    rejected_records = [
        {"errors": ["Duplicate customer_id: 101"]},
        {"errors": ["Duplicate customer_id: 101"]}
    ]

    result = monitor_data_quality(records, rejected_records)

    assert result["duplicate_customer_id_count"] == 2


def test_data_quality_detects_non_positive_customer_ids():

    records = [
        {"customer_id": "0", "email": "a@example.com"}
    ]

    rejected_records = [
        {"errors": ["customer_id must be positive"]}
    ]

    result = monitor_data_quality(records, rejected_records)

    assert result["invalid_customer_id_count"] == 1


def test_missing_optional_email_is_informational():

    records = [
        {"customer_id": "101", "email": None},
        {"customer_id": "102", "email": ""}
    ]

    rejected_records = []

    result = monitor_data_quality(records, rejected_records)

    assert result["missing_optional_email_count"] == 2
    assert result["total_records"] == 2


def test_healthy_records_have_zero_quality_issues():

    records = [
        {
            "customer_id": "101",
            "customer_name": "Aarav",
            "city": "Delhi",
            "signup_source": "Website",
            "email": "aarav@example.com"
        }
    ]

    rejected_records = []

    result = monitor_data_quality(records, rejected_records)

    assert result["total_records"] == 1
    assert result["invalid_customer_id_count"] == 0
    assert result["duplicate_customer_id_count"] == 0
    assert result["missing_customer_name_count"] == 0
    assert result["missing_city_count"] == 0
    assert result["missing_signup_source_count"] == 0
    assert result["missing_optional_email_count"] == 0


def test_data_quality_handles_empty_dataset():

    result = monitor_data_quality([], [])

    assert result["total_records"] == 0
    assert result["invalid_customer_id_count"] == 0
    assert result["duplicate_customer_id_count"] == 0
    assert result["missing_optional_email_count"] == 0

def test_data_quality_status_is_healthy_below_warning_threshold():

    records = [{} for _ in range(10)]
    rejected_records = [
        {"errors": ["Invalid customer_id"]}
    ]

    result = monitor_data_quality(records, rejected_records)

    assert result["rejection_rate_percent"] == 10.0
    assert result["validity_rate_percent"] == 90.0
    assert result["status"] == "HEALTHY"
    assert result["alerts"] == []


def test_data_quality_status_is_warning_above_warning_threshold():

    records = [{} for _ in range(10)]
    rejected_records = [
        {"errors": ["Invalid customer_id"]}
        for _ in range(3)
    ]

    result = monitor_data_quality(records, rejected_records)

    assert result["rejection_rate_percent"] == 30.0
    assert result["validity_rate_percent"] == 70.0
    assert result["status"] == "WARNING"
    assert len(result["alerts"]) == 1


def test_data_quality_status_is_warning_at_error_threshold():

    records = [{} for _ in range(10)]
    rejected_records = [
        {"errors": ["Invalid customer_id"]}
        for _ in range(5)
    ]

    result = monitor_data_quality(records, rejected_records)

    assert result["rejection_rate_percent"] == 50.0
    assert result["status"] == "WARNING"


def test_data_quality_status_is_error_above_error_threshold():

    records = [{} for _ in range(10)]
    rejected_records = [
        {"errors": ["Invalid customer_id"]}
        for _ in range(6)
    ]

    result = monitor_data_quality(records, rejected_records)

    assert result["rejection_rate_percent"] == 60.0
    assert result["validity_rate_percent"] == 40.0
    assert result["status"] == "ERROR"
    assert len(result["alerts"]) == 1
def test_data_quality_warning_is_logged(monkeypatch):

    mock_logger = Mock()

    monkeypatch.setattr(
        "src.ingestion.monitoring.get_logger",
        lambda: mock_logger
    )

    records = [{} for _ in range(10)]

    rejected_records = [
        {"errors": ["Invalid customer_id"]}
        for _ in range(3)
    ]

    result = monitor_data_quality(
        records,
        rejected_records,
        run_id="TEST-WARNING-001"
    )

    mock_logger.warning.assert_called_once()

    alert_details = mock_logger.warning.call_args.kwargs["extra"]

    assert alert_details["event"] == "data_quality_alert"
    assert alert_details["alert_type"] == "DATA_QUALITY_WARNING"
    assert alert_details["rejection_rate_percent"] == 30.0
    assert alert_details["threshold_percent"] == 20.0
    assert alert_details["run_id"] == "TEST-WARNING-001"
    assert result["status"] == "WARNING"


def test_data_quality_error_is_logged(monkeypatch):

    mock_logger = Mock()

    monkeypatch.setattr(
        "src.ingestion.monitoring.get_logger",
        lambda: mock_logger
    )

    records = [{} for _ in range(10)]

    rejected_records = [
        {"errors": ["Invalid customer_id"]}
        for _ in range(6)
    ]

    result = monitor_data_quality(
        records,
        rejected_records,
        run_id="TEST-ERROR-001"
    )

    mock_logger.error.assert_called_once()

    alert_details = mock_logger.error.call_args.kwargs["extra"]

    assert alert_details["event"] == "data_quality_alert"
    assert alert_details["alert_type"] == "DATA_QUALITY_ERROR"
    assert alert_details["rejection_rate_percent"] == 60.0
    assert alert_details["threshold_percent"] == 50.0
    assert alert_details["run_id"] == "TEST-ERROR-001"
    assert result["status"] == "ERROR"