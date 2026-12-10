from datetime import date, datetime
from src.ingestion.load_customers import load_customers
from src.warehouse.loader import load_customer_dimension
from src.warehouse.facts import load_customer_snapshot


def run_customer_warehouse_pipeline(snapshot_date):
    """
    Run customer ingestion followed by warehouse synchronization
    and customer snapshot creation.

    The snapshot date must be supplied explicitly.
    """

    if (
        not isinstance(snapshot_date, date)
        or isinstance(snapshot_date, datetime)
    ):
        raise TypeError(
            "snapshot_date must be a datetime.date instance."
        )


    # Step 1: Run the existing ingestion pipeline.
    ingestion_result = load_customers()

    if ingestion_result["status"] != "SUCCESS":
        raise RuntimeError(
            "Customer ingestion did not complete successfully."
        )

    # Step 2: Skip warehouse processing if no valid records exist.
    if ingestion_result["valid_records"] == 0:
        return {
            "status": "SUCCESS",
            "ingestion": ingestion_result,
            "warehouse": {
                "status": "SKIPPED",
                "reason": "No valid customer records were available.",
            },
        }

    # Step 3: Synchronize the customer dimension.
    dimension_result = load_customer_dimension()

    # Step 4: Create the customer snapshot.
    snapshot_result = load_customer_snapshot(snapshot_date)

    # Step 5: Return a combined execution summary.
    return {
        "status": "SUCCESS",
        "ingestion": ingestion_result,
        "warehouse": {
            "status": "COMPLETED",
            "customer_dimension": dimension_result,
            "customer_snapshot": snapshot_result,
        },
    }