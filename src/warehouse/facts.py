from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import text

from src.database.connection import get_engine


def load_customer_snapshot(snapshot_date, snapshot_run_id=None):
    """
    Capture one row per current customer dimension version.

    Grain:
        One customer per snapshot run.

    Retry behaviour:
        A completed and consistent run with the same UUID and date
        is not inserted again.
        Reusing a UUID with another date is rejected.

    Reliability:
        Manifest and fact records are committed atomically.
        Incomplete or inconsistent existing runs are rejected.
    """

    # ---------------------------------------------------------
    # 1. Validate snapshot date
    # ---------------------------------------------------------

    if (
        not isinstance(snapshot_date, date)
        or isinstance(snapshot_date, datetime)
    ):
        raise TypeError(
            "snapshot_date must be a datetime.date instance."
        )

    # ---------------------------------------------------------
    # 2. Validate or generate snapshot run UUID
    # ---------------------------------------------------------

    if snapshot_run_id is None:
        snapshot_run_id = uuid4()

    elif isinstance(snapshot_run_id, str):
        try:
            snapshot_run_id = UUID(snapshot_run_id)

        except ValueError as exc:
            raise ValueError(
                "snapshot_run_id must be a valid UUID."
            ) from exc

    elif not isinstance(snapshot_run_id, UUID):
        raise TypeError(
            "snapshot_run_id must be a UUID, UUID string, or None."
        )

    snapshot_date_key = int(
        snapshot_date.strftime("%Y%m%d")
    )

    engine = get_engine()

    try:
        with engine.begin() as connection:

            # -------------------------------------------------
            # 3. Serialize snapshot creation
            # -------------------------------------------------

            connection.execute(
                text("""
                    LOCK TABLE dw.fact_customer_snapshot
                    IN SHARE ROW EXCLUSIVE MODE
                """)
            )

            # -------------------------------------------------
            # 4. Protect customer dimension during snapshot
            # -------------------------------------------------

            connection.execute(
                text("""
                    LOCK TABLE dw.dim_customer
                    IN SHARE MODE
                """)
            )

            # -------------------------------------------------
            # 5. Validate snapshot date
            # -------------------------------------------------

            date_exists = connection.execute(
                text("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM dw.dim_date
                        WHERE date_key = :date_key
                    )
                """),
                {
                    "date_key": snapshot_date_key
                },
            ).scalar_one()

            if not date_exists:
                raise ValueError(
                    f"Snapshot date {snapshot_date} "
                    "does not exist in dw.dim_date."
                )

            # -------------------------------------------------
            # 6. Check existing snapshot manifest
            # -------------------------------------------------

            existing_manifest = connection.execute(
                text("""
                    SELECT
                        snapshot_date_key,
                        expected_customer_count,
                        inserted_customer_count,
                        status
                    FROM dw.snapshot_run
                    WHERE snapshot_run_id = :run_id
                """),
                {
                    "run_id": snapshot_run_id
                },
            ).mappings().one_or_none()

            if existing_manifest is not None:

                # Reject reuse of UUID with another date.
                if (
                    existing_manifest["snapshot_date_key"]
                    != snapshot_date_key
                ):
                    raise ValueError(
                        "Snapshot run ID is already associated "
                        "with another snapshot date."
                    )

                # A committed running manifest indicates
                # an inconsistent or manually altered state.
                if existing_manifest["status"] != "completed":
                    raise RuntimeError(
                        "Existing snapshot manifest is not completed."
                    )

                # ---------------------------------------------
                # 7. Verify completed manifest against facts
                # ---------------------------------------------

                actual_run = connection.execute(
                    text("""
                        SELECT
                            COUNT(*) AS row_count,
                            MIN(snapshot_date_key) AS min_date_key,
                            MAX(snapshot_date_key) AS max_date_key
                        FROM dw.fact_customer_snapshot
                        WHERE snapshot_run_id = :run_id
                    """),
                    {
                        "run_id": snapshot_run_id
                    },
                ).mappings().one()

                expected_count = (
                    existing_manifest["expected_customer_count"]
                )

                if (
                    existing_manifest["inserted_customer_count"]
                    != expected_count
                    or actual_run["row_count"] != expected_count
                    or actual_run["min_date_key"] != snapshot_date_key
                    or actual_run["max_date_key"] != snapshot_date_key
                ):
                    raise RuntimeError(
                        "Snapshot manifest and fact records "
                        "are inconsistent."
                    )

                # Idempotent retry: do not insert again.
                return {
                    "snapshot_run_id": str(snapshot_run_id),
                    "snapshot_date": snapshot_date.isoformat(),
                    "inserted_rows": 0,
                    "already_processed": True,
                }

            # -------------------------------------------------
            # 8. Defensive orphan fact check
            # -------------------------------------------------

            orphan_count = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM dw.fact_customer_snapshot
                    WHERE snapshot_run_id = :run_id
                """),
                {
                    "run_id": snapshot_run_id
                },
            ).scalar_one()

            if orphan_count > 0:
                raise RuntimeError(
                    "Snapshot fact records exist without "
                    "a corresponding manifest."
                )

            # -------------------------------------------------
            # 9. Read current customer dimension versions
            # -------------------------------------------------

            current_customers = connection.execute(
                text("""
                    SELECT customer_key
                    FROM dw.dim_customer
                    WHERE is_current = TRUE
                    ORDER BY customer_id
                """)
            ).mappings().all()

            if not current_customers:
                raise RuntimeError(
                    "Cannot create a customer snapshot: "
                    "no current customer dimension records exist."
                )

            expected_count = len(current_customers)

            # -------------------------------------------------
            # 10. Insert RUNNING manifest
            # -------------------------------------------------

            connection.execute(
                text("""
                    INSERT INTO dw.snapshot_run (
                        snapshot_run_id,
                        snapshot_date_key,
                        expected_customer_count,
                        inserted_customer_count,
                        status
                    )
                    VALUES (
                        :run_id,
                        :date_key,
                        :expected_count,
                        0,
                        'running'
                    )
                """),
                {
                    "run_id": snapshot_run_id,
                    "date_key": snapshot_date_key,
                    "expected_count": expected_count,
                },
            )

            # -------------------------------------------------
            # 11. Insert snapshot fact records
            # -------------------------------------------------

            insert_result = connection.execute(
                text("""
                    INSERT INTO dw.fact_customer_snapshot (
                        snapshot_run_id,
                        snapshot_date_key,
                        customer_key,
                        customer_count
                    )
                    VALUES (
                        :run_id,
                        :date_key,
                        :customer_key,
                        1
                    )
                """),
                [
                    {
                        "run_id": snapshot_run_id,
                        "date_key": snapshot_date_key,
                        "customer_key": customer["customer_key"],
                    }
                    for customer in current_customers
                ],
            )

            inserted_rows = insert_result.rowcount

            # -------------------------------------------------
            # 12. Verify fact insertion
            # -------------------------------------------------

            if inserted_rows != expected_count:
                raise RuntimeError(
                    "Snapshot insert count does not match "
                    "the number of current customers."
                )

            # -------------------------------------------------
            # 13. Complete the manifest
            # -------------------------------------------------

            completion_result = connection.execute(
                text("""
                    UPDATE dw.snapshot_run
                    SET
                        inserted_customer_count = :inserted_count,
                        status = 'completed',
                        completed_at = CURRENT_TIMESTAMP
                    WHERE snapshot_run_id = :run_id
                      AND status = 'running'
                """),
                {
                    "inserted_count": inserted_rows,
                    "run_id": snapshot_run_id,
                },
            )

            if completion_result.rowcount != 1:
                raise RuntimeError(
                    "Snapshot manifest could not be marked completed."
                )

        # -----------------------------------------------------
        # 14. Transaction committed successfully
        # -----------------------------------------------------

        return {
            "snapshot_run_id": str(snapshot_run_id),
            "snapshot_date": snapshot_date.isoformat(),
            "inserted_rows": inserted_rows,
            "already_processed": False,
        }

    finally:
        # Always release database engine resources.
        engine.dispose()