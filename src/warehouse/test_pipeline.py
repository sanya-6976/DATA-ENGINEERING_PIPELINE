
from datetime import date
from unittest.mock import Mock

import pytest

from src.warehouse import pipeline


def test_successful_customer_warehouse_pipeline(monkeypatch):
    execution_order = []
    snapshot_date = date(2026, 12, 10)

    ingestion_result = {
        "status": "SUCCESS",
        "run_id": "ETL-test123",
        "records_extracted": 10,
        "valid_records": 8,
        "rejected_records": 2,
        "inserted_records": 5,
        "monitoring_status": "HEALTHY",
        "alert_count": 0,
    }

    dimension_result = {
        "inserted_versions": 2,
        "expired_versions": 1,
        "unchanged_customers": 6,
    }

    snapshot_result = {
        "snapshot_run_id": "test-uuid",
        "snapshot_date": "2026-12-10",
        "inserted_rows": 8,
        "already_processed": False,
    }

    def fake_ingestion():
        execution_order.append("ingestion")
        return ingestion_result

    def fake_dimension():
        execution_order.append("dimension")
        return dimension_result

    def fake_snapshot(received_date):
        execution_order.append("snapshot")
        assert received_date == snapshot_date
        return snapshot_result

    monkeypatch.setattr(
        pipeline, "load_customers", fake_ingestion
    )
    monkeypatch.setattr(
        pipeline, "load_customer_dimension", fake_dimension
    )
    monkeypatch.setattr(
        pipeline, "load_customer_snapshot", fake_snapshot
    )

    result = pipeline.run_customer_warehouse_pipeline(
        snapshot_date
    )

    assert result["status"] == "SUCCESS"
    assert result["ingestion"] == ingestion_result
    assert result["warehouse"]["status"] == "COMPLETED"
    assert (
        result["warehouse"]["customer_dimension"]
        == dimension_result
    )
    assert (
        result["warehouse"]["customer_snapshot"]
        == snapshot_result
    )

    assert execution_order == [
        "ingestion",
        "dimension",
        "snapshot",
    ]


def test_pipeline_skips_warehouse_when_no_valid_records(
    monkeypatch,
):
    snapshot_date = date(2026, 12, 10)

    ingestion_result = {
        "status": "SUCCESS",
        "run_id": "ETL-test456",
        "records_extracted": 5,
        "valid_records": 0,
        "rejected_records": 5,
        "inserted_records": 0,
        "monitoring_status": "HEALTHY",
        "alert_count": 0,
    }

    mock_dimension = Mock()
    mock_snapshot = Mock()

    monkeypatch.setattr(
        pipeline, "load_customers",
        lambda: ingestion_result,
    )
    monkeypatch.setattr(
        pipeline, "load_customer_dimension",
        mock_dimension,
    )
    monkeypatch.setattr(
        pipeline, "load_customer_snapshot",
        mock_snapshot,
    )

    result = pipeline.run_customer_warehouse_pipeline(
        snapshot_date
    )

    assert result["status"] == "SUCCESS"
    assert result["warehouse"]["status"] == "SKIPPED"

    mock_dimension.assert_not_called()
    mock_snapshot.assert_not_called()


def test_pipeline_stops_when_ingestion_is_not_successful(
    monkeypatch,
):
    snapshot_date = date(2026, 12, 10)

    monkeypatch.setattr(
        pipeline,
        "load_customers",
        lambda: {
            "status": "FAILED",
            "valid_records": 5,
        },
    )

    mock_dimension = Mock()
    mock_snapshot = Mock()

    monkeypatch.setattr(
        pipeline, "load_customer_dimension",
        mock_dimension,
    )
    monkeypatch.setattr(
        pipeline, "load_customer_snapshot",
        mock_snapshot,
    )

    with pytest.raises(
        RuntimeError,
        match="Customer ingestion did not complete successfully",
    ):
        pipeline.run_customer_warehouse_pipeline(
            snapshot_date
        )

    mock_dimension.assert_not_called()
    mock_snapshot.assert_not_called()


def test_snapshot_is_not_created_when_dimension_sync_fails(
    monkeypatch,
):
    snapshot_date = date(2026, 12, 10)

    monkeypatch.setattr(
        pipeline,
        "load_customers",
        lambda: {
            "status": "SUCCESS",
            "valid_records": 5,
        },
    )

    def fail_dimension():
        raise RuntimeError("Dimension synchronization failed")

    mock_snapshot = Mock()

    monkeypatch.setattr(
        pipeline, "load_customer_dimension",
        fail_dimension,
    )
    monkeypatch.setattr(
        pipeline, "load_customer_snapshot",
        mock_snapshot,
    )

    with pytest.raises(
        RuntimeError,
        match="Dimension synchronization failed",
    ):
        pipeline.run_customer_warehouse_pipeline(
            snapshot_date
        )

    mock_snapshot.assert_not_called()
def test_pipeline_rejects_invalid_snapshot_date_before_ingestion(
    monkeypatch,
):
    mock_ingestion = Mock()

    monkeypatch.setattr(
        pipeline, "load_customers", mock_ingestion
    )

    with pytest.raises(
        TypeError,
        match="snapshot_date must be a datetime.date instance",
    ):
        pipeline.run_customer_warehouse_pipeline(
            "2026-12-10"
        )

    mock_ingestion.assert_not_called()