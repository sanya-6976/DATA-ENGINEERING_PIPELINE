
from src.ingestion.monitoring import monitor_pipeline_health


def test_pipeline_health_when_all_metrics_are_normal():

    result = monitor_pipeline_health(
        records_extracted=100,
        valid_records=95,
        rejected_records=5,
        inserted_records=95,
        total_execution_time_seconds=10
    )

    assert result["status"] == "HEALTHY"
    assert result["rejection_rate_percent"] == 5.0
    assert result["alerts"] == []


def test_pipeline_health_warning_when_rejection_rate_exceeds_warning_threshold():

    result = monitor_pipeline_health(
        records_extracted=100,
        valid_records=75,
        rejected_records=25,
        inserted_records=75,
        total_execution_time_seconds=10
    )

    assert result["status"] == "WARNING"
    assert result["rejection_rate_percent"] == 25.0
    assert len(result["alerts"]) == 1
    assert "High rejection rate detected" in result["alerts"][0]


def test_pipeline_health_warning_at_exact_error_threshold():

    result = monitor_pipeline_health(
        records_extracted=100,
        valid_records=50,
        rejected_records=50,
        inserted_records=50,
        total_execution_time_seconds=10
    )

    assert result["status"] == "WARNING"
    assert result["rejection_rate_percent"] == 50.0
    assert len(result["alerts"]) == 1
    assert "High rejection rate detected" in result["alerts"][0]


def test_pipeline_health_error_when_rejection_rate_exceeds_error_threshold():

    result = monitor_pipeline_health(
        records_extracted=100,
        valid_records=40,
        rejected_records=60,
        inserted_records=40,
        total_execution_time_seconds=10
    )

    assert result["status"] == "ERROR"
    assert result["rejection_rate_percent"] == 60.0
    assert len(result["alerts"]) == 1
    assert "Critical rejection rate detected" in result["alerts"][0]


def test_pipeline_health_warning_when_no_records_are_extracted():

    result = monitor_pipeline_health(
        records_extracted=0,
        valid_records=0,
        rejected_records=0,
        inserted_records=0,
        total_execution_time_seconds=2
    )

    assert result["status"] == "WARNING"
    assert result["rejection_rate_percent"] == 0.0
    assert len(result["alerts"]) == 1
    assert "No records were extracted" in result["alerts"][0]


def test_pipeline_health_warning_when_execution_time_exceeds_threshold():

    result = monitor_pipeline_health(
        records_extracted=100,
        valid_records=100,
        rejected_records=0,
        inserted_records=100,
        total_execution_time_seconds=35
    )

    assert result["status"] == "WARNING"
    assert result["rejection_rate_percent"] == 0.0
    assert len(result["alerts"]) == 1
    assert "execution time exceeded" in result["alerts"][0]


def test_pipeline_health_handles_multiple_alerts():

    result = monitor_pipeline_health(
        records_extracted=100,
        valid_records=40,
        rejected_records=60,
        inserted_records=40,
        total_execution_time_seconds=45
    )

    assert result["status"] == "ERROR"
    assert result["rejection_rate_percent"] == 60.0
    assert len(result["alerts"]) == 2

    assert any(
        "Critical rejection rate detected" in alert
        for alert in result["alerts"]
    )

    assert any(
        "execution time exceeded" in alert
        for alert in result["alerts"]
    )


def test_pipeline_health_supports_custom_thresholds():

    result = monitor_pipeline_health(
        records_extracted=100,
        valid_records=85,
        rejected_records=15,
        inserted_records=85,
        total_execution_time_seconds=10,
        rejection_warning_percent=10,
        rejection_error_percent=40,
        execution_warning_seconds=20
    )

    assert result["status"] == "WARNING"
    assert result["rejection_rate_percent"] == 15.0
    assert len(result["alerts"]) == 1
    assert "High rejection rate detected" in result["alerts"][0]
