
from src.ingestion.logger_config import get_logger


# Default monitoring thresholds.
DEFAULT_REJECTION_WARNING_PERCENT = 20.0
DEFAULT_REJECTION_ERROR_PERCENT = 50.0
DEFAULT_EXECUTION_WARNING_SECONDS = 30.0


def monitor_pipeline_health(
    records_extracted,
    valid_records,
    rejected_records,
    inserted_records,
    total_execution_time_seconds,
    rejection_warning_percent=DEFAULT_REJECTION_WARNING_PERCENT,
    rejection_error_percent=DEFAULT_REJECTION_ERROR_PERCENT,
    execution_warning_seconds=DEFAULT_EXECUTION_WARNING_SECONDS, 
    run_id=None
):
    """
    Monitor ETL pipeline health using execution metrics.

    Returns:
        dict: Monitoring results and generated alerts.
    """

    # Reuse the existing ETL logger.
    logger = get_logger()

    # Store all monitoring findings.
    monitoring_results = {
        "status": "HEALTHY",
        "rejection_rate_percent": 0.0,
        "alerts": []
    }

    # Calculate the rejection rate safely.
    if records_extracted > 0:
        rejection_rate = (
            rejected_records / records_extracted
        ) * 100
    else:
        rejection_rate = 0.0

    # Store the calculated rejection rate.
    monitoring_results["rejection_rate_percent"] = round(
        rejection_rate, 2
    )

    # Check whether the pipeline extracted any records.
    if records_extracted == 0:

        message = (
            "No records were extracted from the input file."
        )

        monitoring_results["status"] = "WARNING"
        monitoring_results["alerts"].append(message)

        logger.warning(
            message,
            extra={
                "event": "monitoring_alert",
                "alert_type": "ZERO_RECORDS",
                "records_extracted": records_extracted , 
                "run_id": run_id,
            }
        )

    # Check whether the rejection rate exceeds the error threshold.
    if rejection_rate > rejection_error_percent:

        message = (
            f"Critical rejection rate detected: "
            f"{rejection_rate:.2f}%"
        )

        monitoring_results["status"] = "ERROR"
        monitoring_results["alerts"].append(message)

        logger.error(
            message,
            extra={
                "event": "monitoring_alert",
                "alert_type": "HIGH_REJECTION_RATE",
                "rejection_rate_percent": round(rejection_rate, 2),
                "threshold_percent": rejection_error_percent, 
                "run_id": run_id,
            }
        )

    # Check whether the rejection rate exceeds the warning threshold.
    elif rejection_rate > rejection_warning_percent:

        message = (
            f"High rejection rate detected: "
            f"{rejection_rate:.2f}%"
        )

        if monitoring_results["status"] == "HEALTHY":
            monitoring_results["status"] = "WARNING"

        monitoring_results["alerts"].append(message)

        logger.warning(
            message,
            extra={
                "event": "monitoring_alert",
                "alert_type": "HIGH_REJECTION_RATE",
                "rejection_rate_percent": round(rejection_rate, 2),
                "threshold_percent": rejection_warning_percent, 
                "run_id": run_id,
            }
        )

    # Check whether pipeline execution exceeded the time threshold.
    if total_execution_time_seconds > execution_warning_seconds:

        message = (
            f"Pipeline execution time exceeded the threshold: "
            f"{total_execution_time_seconds:.2f} seconds"
        )

        if monitoring_results["status"] == "HEALTHY":
            monitoring_results["status"] = "WARNING"

        monitoring_results["alerts"].append(message)

        logger.warning(
            message,
            extra={
                "event": "monitoring_alert",
                "alert_type": "HIGH_EXECUTION_TIME",
                "execution_time_seconds": total_execution_time_seconds,
                "threshold_seconds": execution_warning_seconds, 
                "run_id": run_id,
            }
        )

    # Log the final monitoring summary.
    logger.info(
        "Pipeline health monitoring completed.",
        extra={
            "event": "monitoring_completed",
            "run_id": run_id,
            "monitoring_status": monitoring_results["status"],
            "rejection_rate_percent": monitoring_results[
                "rejection_rate_percent"
            ],
            "alert_count": len(monitoring_results["alerts"])
        }
    )

    # Return all monitoring findings.
    return monitoring_results


def monitor_data_quality(records, rejected_records, run_id=None):
    """
    Calculate field-level data quality metrics.

    Args:
        records: All records extracted from the CSV.
        rejected_records: Rejected records with validation errors.
        run_id: Unique ETL pipeline run identifier.

    Returns:
        dict: Field-level data quality metrics.
    """

    logger = get_logger()

    # Initialize individual data quality counters.
    quality_metrics = {
        "total_records": len(records),
        "invalid_customer_id_count": 0,
        "duplicate_customer_id_count": 0,
        "missing_customer_name_count": 0,
        "missing_city_count": 0,
        "missing_signup_source_count": 0,
        "missing_optional_email_count": 0
    }

    # Inspect validation errors from rejected records.
    for item in rejected_records:

        errors = item.get("errors", [])

        for error in errors:

            if error == "Invalid customer_id":
                quality_metrics["invalid_customer_id_count"] += 1

            elif error == "customer_id must be positive":
                quality_metrics["invalid_customer_id_count"] += 1

            elif error.startswith("Duplicate customer_id"):
                quality_metrics["duplicate_customer_id_count"] += 1

            elif error == "Customer name is empty":
                quality_metrics["missing_customer_name_count"] += 1

            elif error == "City is empty":
                quality_metrics["missing_city_count"] += 1

            elif error == "Signup source is empty":
                quality_metrics["missing_signup_source_count"] += 1

    # Count missing optional email values across all records.
    for record in records:

        email = record.get("email")

        if email is None or (
            isinstance(email, str) and not email.strip()
        ):
            quality_metrics["missing_optional_email_count"] += 1

    # Log the completed data quality report.
    logger.info(
        "Data quality monitoring completed.",
        extra={
            "event": "data_quality_completed",
            "run_id": run_id,
            **quality_metrics
        }
    )

    return quality_metrics
