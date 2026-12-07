import math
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

       # Validate pipeline record counts.
    record_counts = {
        "records_extracted": records_extracted,
        "valid_records": valid_records,
        "rejected_records": rejected_records,
        "inserted_records": inserted_records,
    }

    for name, count in record_counts.items():
        if isinstance(count, bool) or not isinstance(count, int):
            raise ValueError(
                f"{name} must be a non-negative integer."
            )

        if count < 0:
            raise ValueError(
                f"{name} must be a non-negative integer."
            )

    if valid_records + rejected_records != records_extracted:
        raise ValueError(
            "valid_records and rejected_records must sum "
            "to records_extracted."
        )

    if inserted_records > valid_records:
        raise ValueError(
            "inserted_records cannot exceed valid_records."
        )

        # Validate execution time and monitoring thresholds.
    numeric_values = {
        "total_execution_time_seconds": total_execution_time_seconds,
        "rejection_warning_percent": rejection_warning_percent,
        "rejection_error_percent": rejection_error_percent,
        "execution_warning_seconds": execution_warning_seconds,
    }

    for name, value in numeric_values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(
                f"{name} must be a finite, non-negative number."
            )

        try:
            is_finite = math.isfinite(value)
        except (OverflowError, TypeError):
            is_finite = False

        if not is_finite or value < 0:
            raise ValueError(
                f"{name} must be a finite, non-negative number."
            )

    if not 0 <= rejection_warning_percent <= 100:
        raise ValueError(
            "rejection_warning_percent must be between 0 and 100."
        )

    if not 0 <= rejection_error_percent <= 100:
        raise ValueError(
            "rejection_error_percent must be between 0 and 100."
        )

    if rejection_warning_percent > rejection_error_percent:
        raise ValueError(
            "rejection_warning_percent cannot exceed "
            "rejection_error_percent."
        )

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


def monitor_data_quality(records, rejected_records,rejection_warning_percent=DEFAULT_REJECTION_WARNING_PERCENT,
    rejection_error_percent=DEFAULT_REJECTION_ERROR_PERCENT,run_id=None):


    # Validate the input collections.
    if not isinstance(records, (list, tuple)):
        raise ValueError("records must be a list or tuple.")

    if not isinstance(rejected_records, (list, tuple)):
        raise ValueError("rejected_records must be a list or tuple.")

    # Every record must be a dictionary.
    if not all(isinstance(record, dict) for record in records):
        raise ValueError("Every record must be a dictionary.")

    if not all(isinstance(record, dict) for record in rejected_records):
        raise ValueError("Every rejected record must be a dictionary.")

    # Rejected records cannot exceed the total extracted records.
    if len(rejected_records) > len(records):
        raise ValueError(
            "Rejected records cannot exceed total records."
        )

    # Validate the error collection and its individual messages.
    for item in rejected_records:
        errors = item.get("errors", [])

        if not isinstance(errors, (list, tuple)):
            raise ValueError(
                "Validation errors must be a list or tuple."
            )

        if not all(isinstance(error, str) for error in errors):
            raise ValueError(
                "Every validation error must be a string."
            )

    # Validate rejection thresholds.
    thresholds = {
        "rejection_warning_percent": rejection_warning_percent,
        "rejection_error_percent": rejection_error_percent,
    }

    for name, value in thresholds.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a finite number.")

        try:
            is_finite = math.isfinite(value)
        except (OverflowError, TypeError):
            is_finite = False

        if not is_finite or not 0 <= value <= 100:
            raise ValueError(
                f"{name} must be between 0 and 100."
            )

    if rejection_warning_percent > rejection_error_percent:
        raise ValueError(
            "Warning threshold cannot exceed error threshold."
        )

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

    total_records = len(records)
    rejected_count = len(rejected_records)
    valid_count = total_records - rejected_count

    # Calculate validity and rejection rates safely.
    if total_records > 0:
        validity_rate = (valid_count / total_records) * 100
        rejection_rate = (rejected_count / total_records) * 100
    else:
        validity_rate = 0.0
        rejection_rate = 0.0

    # Initialize individual data quality counters.
    quality_metrics = {
        "total_records": total_records,
        "valid_records": valid_count,
        "rejected_records": rejected_count,
        "validity_rate_percent": round(validity_rate, 2),
        "rejection_rate_percent": round(rejection_rate, 2),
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

            if error in (
                "Invalid customer_id",
                "customer_id must be positive"
            ):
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

    
    # Evaluate data quality using rejection thresholds.
    quality_status = "HEALTHY"
    quality_alerts = []

    # Critical data-quality condition.
    if rejection_rate > rejection_error_percent:

        quality_status = "ERROR"

        message = (
            f"Critical data rejection rate detected: "
            f"{rejection_rate:.2f}%"
        )

        quality_alerts.append(message)

        logger.error(
            message,
            extra={
                "event": "data_quality_alert",
                "alert_type": "DATA_QUALITY_ERROR",
                "rejection_rate_percent": round(rejection_rate, 2),
                "threshold_percent": rejection_error_percent,
                "run_id": run_id
            }
        )

    # Warning data-quality condition.
    elif rejection_rate > rejection_warning_percent:

        quality_status = "WARNING"

        message = (
            f"High data rejection rate detected: "
            f"{rejection_rate:.2f}%"
        )

        quality_alerts.append(message)

        logger.warning(
            message,
            extra={
                "event": "data_quality_alert",
                "alert_type": "DATA_QUALITY_WARNING",
                "rejection_rate_percent": round(rejection_rate, 2),
                "threshold_percent": rejection_warning_percent,
                "run_id": run_id
            }
        )

    # Add quality status and alerts to the results.
    quality_metrics["status"] = quality_status
    quality_metrics["alerts"] = quality_alerts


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

