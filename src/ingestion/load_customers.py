import csv
import sys
import time
import uuid
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

from src.database.connection import get_engine
from src.ingestion.extract_csv import extract_customers, CSV_PATH
from src.ingestion.validate_customers import validate_customers
from src.ingestion.schema_validator import validate_csv_schema
from src.ingestion.save_rejected import save_rejected_records
from src.ingestion.logger_config import get_logger
from src.ingestion.monitoring import (monitor_pipeline_health , 
             monitor_data_quality
)                         
from src.ingestion.retry import execute_with_retry


logger = get_logger()

def classify_exception(error, failure_stage):
    """Classify an ETL failure using its exception type and pipeline stage."""

    # File-related failures.
    if isinstance(error, FileNotFoundError):
        return "FILE_NOT_FOUND"

    if isinstance(error, PermissionError):
        return "PERMISSION_ERROR"

    if isinstance(error, UnicodeDecodeError):
        return "ENCODING_ERROR"

    if isinstance(error, csv.Error):
        return "CSV_ERROR"

    if isinstance(error, OSError):
        return "FILESYSTEM_ERROR"

    # Database-related failures.
    if isinstance(error, IntegrityError):
        return "DATABASE_INTEGRITY_ERROR"

    if isinstance(error, OperationalError):
        return "DATABASE_CONNECTION_ERROR"

    if isinstance(error, SQLAlchemyError):
        return "DATABASE_ERROR"

    # Stage-specific failures.
    if failure_stage == "schema_validation" and isinstance(error, ValueError):
        return "SCHEMA_ERROR"

    if failure_stage == "database_loading":
        if isinstance(error, (KeyError, ValueError)):
            return "CONFIGURATION_ERROR"

    return "UNEXPECTED_ERROR"



INSERT_CUSTOMER = text("""
    INSERT INTO customers (
        customer_id,
        customer_name,
        city,
        signup_source,
        email
    )
    VALUES (
        :customer_id,
        :customer_name,
        :city,
        :signup_source,
        :email
    )
    ON CONFLICT (customer_id) DO NOTHING;
""")


def load_customers():
    """Run the complete customer ETL pipeline."""

    # Generate a unique ID for this pipeline execution.
    run_id = f"ETL-{uuid.uuid4().hex[:12]}"

    #initizlize the failure flag
    failure_stage = "initialization"

    # Capture the pipeline start timestamp in UTC.
    pipeline_start_time = datetime.now(timezone.utc).isoformat()

    # Start measuring total execution duration.
    pipeline_start = time.perf_counter()

    logger.info(
        "ETL pipeline started.",
        extra={
            "event": "pipeline_started",
            "run_id": run_id,
            "pipeline_start_time": pipeline_start_time,
            "status": "RUNNING"
        }
    )

    try:

        failure_stage = "schema_validation"
        # STEP 1: Validate CSV schema.
        validate_csv_schema(CSV_PATH)

        logger.info(
            "CSV schema validation completed successfully.",
            extra={
                "event": "schema_validation_completed",
                "run_id": run_id
            }
        )

        failure_stage = "extraction"
        
        # STEP 2: Extract records from CSV.
        extraction_start = time.perf_counter()

        records = extract_customers()

        extraction_time = time.perf_counter() - extraction_start

        logger.info(
            "Extraction completed.",
            extra={
                "event": "extraction_completed",
                "run_id": run_id,
                "records_extracted": len(records),
                "execution_time_seconds": round(extraction_time, 4)
            }
        )

        # STEP 3: Validate individual records.
        failure_stage = "record_validation"
        validation_start = time.perf_counter()

        valid_records, rejected_records = validate_customers(records)

        validation_time = time.perf_counter() - validation_start

        logger.info(
            "Validation completed.",
            extra={
                "event": "validation_completed",
                "run_id": run_id,
                "valid_records": len(valid_records),
                "rejected_records": len(rejected_records),
                "execution_time_seconds": round(validation_time, 4)
            }
        )

        # STEP 4: Save rejected records.
        failure_stage = "rejected_record_saving"
        rejection_start = time.perf_counter()

        save_rejected_records(rejected_records, run_id)

        rejection_time = time.perf_counter() - rejection_start

        logger.info(
            "Rejected-record handling completed.",
            extra={
                "event": "rejected_records_saved",
                "run_id": run_id,
                "rejected_records": len(rejected_records),
                "execution_time_seconds": round(rejection_time, 4)
            }
        )

        # STEP 5: Load valid records into PostgreSQL.
        failure_stage = "database_loading"
        inserted_count = 0
        loading_time = 0.0

        if valid_records:
            loading_start = time.perf_counter()
            engine = None

            try:
                engine = get_engine()

                def insert_records():
                    with engine.begin() as connection:
                        result = connection.execute(
                            INSERT_CUSTOMER,
                            valid_records
                        )

                    return result.rowcount

                inserted_count = execute_with_retry(
                    operation=insert_records,
                    max_attempts=3,
                    base_delay=1,
                    run_id=run_id,
                )

                logger.info(
                    "Database transaction committed successfully.",
                    extra={
                        "event": "database_transaction_committed",
                        "run_id": run_id,
                        "valid_records": len(valid_records),
                        "inserted_records": inserted_count,
                    }
                )

            except OperationalError:
                logger.error(
                    "Database connection or operational error occurred.",
                    extra={
                        "event": "database_operational_error",
                        "run_id": run_id
                    }
                )
                raise

            except IntegrityError:
                logger.error(
                    "Database integrity error occurred.",
                    extra={
                        "event": "database_integrity_error",
                        "run_id": run_id
                    }
                )
                raise

            except SQLAlchemyError:
                logger.error(
                    "SQLAlchemy database error occurred.",
                    extra={
                        "event": "database_error",
                        "run_id": run_id
                    }
                )
                raise

            finally:
                if engine is not None:
                    active_error = sys.exc_info()[0] is not None
                    try:
                        engine.dispose()
                    except Exception:
                        logger.exception(
                            "Database engine disposal failed.",
                            extra={
                                "event": "database_engine_disposal_failed",
                                "run_id": run_id
                            }
                        )
                        if not active_error:
                            raise
                    else:
                        logger.info(
                            "Database engine disposed.",
                            extra={
                                "event": "database_engine_disposed",
                                "run_id": run_id
                            }
                        )

                loading_time = time.perf_counter() - loading_start

            logger.info(
                "Database loading stage completed.",
                extra={
                    "event": "database_loading_completed",
                    "run_id": run_id,
                    "valid_records": len(valid_records),
                    "inserted_records": inserted_count,
                    "execution_time_seconds": round(loading_time, 4)
                }
            )

        else:
            logger.info(
                "No valid records available. Database loading skipped.",
                extra={
                    "event": "database_loading_skipped",
                    "run_id": run_id
                }
            )

        # STEP 6: Calculate pipeline performance metrics.
        failure_stage = "metrics_calculation"
        total_time = time.perf_counter() - pipeline_start

        throughput = (
            len(records) / total_time
            if total_time > 0
            else 0.0
        )

        logger.info(
            "Pipeline performance metrics calculated.",
            extra={
                "event": "pipeline_metrics",
                "run_id": run_id,
                "records_extracted": len(records),
                "valid_records": len(valid_records),
                "rejected_records": len(rejected_records),
                "inserted_records": inserted_count,
                "extraction_time_seconds": round(extraction_time, 4),
                "validation_time_seconds": round(validation_time, 4),
                "rejection_time_seconds": round(rejection_time, 4),
                "loading_time_seconds": round(loading_time, 4),
                "total_execution_time_seconds": round(total_time, 4),
                "throughput_records_per_second": round(throughput, 2)
            }
        )


        # STEP 6.1: Monitor pipeline health.
        monitoring_results = monitor_pipeline_health(
            records_extracted=len(records),
            valid_records=len(valid_records),
            rejected_records=len(rejected_records),
            inserted_records=inserted_count,
            total_execution_time_seconds=total_time, 
            run_id=run_id,
        )

        logger.info(
            "Pipeline health monitoring results recorded.",
            extra={
                "event": "pipeline_health_results",
                "run_id": run_id,
                "monitoring_status": monitoring_results["status"],
                "rejection_rate_percent": (
                    monitoring_results["rejection_rate_percent"]
                ),
                "alert_count": len(monitoring_results["alerts"])
            }
        )
        # STEP 6.2: Monitor field-level data quality.
        data_quality_results = monitor_data_quality(
                    records=records,
                    rejected_records=rejected_records,
                    run_id=run_id
                )
        
        logger.info(
                    "Data quality monitoring results recorded.",
                    extra={
                        "event": "data_quality_results",
                        "run_id": run_id,
                        **data_quality_results
                    }
                )


        # STEP 7: Report successful pipeline execution.
        logger.info(
            "Database loading completed. Inserted: %s",
            inserted_count
        )

        print("\n========== ETL PIPELINE SUMMARY ==========")
        print(f"Run ID                  : {run_id}")
        print(f"Total records extracted : {len(records)}")
        print(f"Valid records           : {len(valid_records)}")
        print(f"Rejected records        : {len(rejected_records)}")
        print(f"Records inserted        : {inserted_count}")
        print(f"Extraction time         : {extraction_time:.4f} seconds")
        print(f"Validation time         : {validation_time:.4f} seconds")
        print(f"Rejection save time      : {rejection_time:.4f} seconds")
        print(f"Database loading time   : {loading_time:.4f} seconds")
        print(f"Total execution time    : {total_time:.4f} seconds")
        print(f"Throughput              : {throughput:.2f} records/second")
        print("Pipeline status         : SUCCESS")
        print("==========================================")

        # Record successful completion.
        pipeline_end_time = datetime.now(timezone.utc).isoformat()

        logger.info(
            "ETL pipeline completed successfully.",
            extra={
                "event": "pipeline_completed",
                "run_id": run_id,
                "pipeline_start_time": pipeline_start_time,
                "pipeline_end_time": pipeline_end_time,
                "status": "SUCCESS",
                "records_extracted": len(records),
                "valid_records": len(valid_records),
                "rejected_records": len(rejected_records),
                "inserted_records": inserted_count,
                "total_execution_time_seconds": round(
                    time.perf_counter() - pipeline_start,
                    4
                )
            }
        )

        return {
            "run_id": run_id,
            "status": "SUCCESS",
            "records_extracted": len(records),
            "valid_records": len(valid_records),
            "rejected_records": len(rejected_records),
            "inserted_records": inserted_count,
            "monitoring_status": monitoring_results["status"],
            "alert_count": len(monitoring_results["alerts"]),
        }

        

        

    except Exception as error:

        # Identify the category of the pipeline failure.
        failure_type = classify_exception(error, failure_stage)

        # Record failure only when an actual exception occurs.
        pipeline_end_time = datetime.now(timezone.utc).isoformat()

        logger.exception(
            "ETL pipeline failed.",
            extra={
                "event": "pipeline_failed",
                "run_id": run_id,
                "failure_stage": failure_stage,
                "failure_type": failure_type,
                "pipeline_start_time": pipeline_start_time,
                "pipeline_end_time": pipeline_end_time,
                "status": "FAILED",
                "total_execution_time_seconds": round(
                    time.perf_counter() - pipeline_start,
                    4
                )
            }
        )

        # Re-raise the original exception.
        raise


if __name__ == "__main__":
    load_customers()
