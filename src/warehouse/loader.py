from sqlalchemy import text

from src.database.connection import get_engine
from src.warehouse.dimensions import build_date_dimension_rows


INSERT_DATE_DIMENSION_SQL = text("""
    INSERT INTO dw.dim_date (
        date_key,
        full_date,
        day_of_month,
        month_number,
        quarter_number,
        year_number,
        day_name,
        weekday_number
    )
    VALUES (
        :date_key,
        :full_date,
        :day_of_month,
        :month_number,
        :quarter_number,
        :year_number,
        :day_name,
        :weekday_number
    )
    ON CONFLICT (date_key) DO NOTHING
""")


SELECT_SOURCE_CUSTOMERS_SQL = text("""
    SELECT
        customer_id,
        customer_name,
        city,
        signup_source,
        email
    FROM public.customers
    ORDER BY customer_id
""")


SELECT_CURRENT_CUSTOMERS_SQL = text("""
    SELECT
        customer_key,
        customer_id,
        customer_name,
        city,
        signup_source,
        email
    FROM dw.dim_customer
    WHERE is_current = TRUE
    ORDER BY customer_id
    FOR UPDATE
""")


GET_OBSERVATION_TIMESTAMP_SQL = text("""
    SELECT CURRENT_TIMESTAMP
""")


EXPIRE_CUSTOMER_VERSION_SQL = text("""
    UPDATE dw.dim_customer
    SET
        effective_end_at = :observed_at,
        is_current = FALSE
    WHERE
        customer_key = :customer_key
        AND is_current = TRUE
""")


INSERT_CUSTOMER_VERSION_SQL = text("""
    INSERT INTO dw.dim_customer (
        customer_id,
        customer_name,
        city,
        signup_source,
        email,
        effective_start_at,
        effective_end_at,
        is_current
    )
    VALUES (
        :customer_id,
        :customer_name,
        :city,
        :signup_source,
        :email,
        :observed_at,
        NULL,
        TRUE
    )
""")


def load_date_dimension(start_date, end_date):
    """
    Generate and load calendar dimension records into PostgreSQL.

    Existing date keys are skipped, making repeated loads idempotent.

    Returns the number of rows inserted by PostgreSQL.
    """

    rows = build_date_dimension_rows(start_date, end_date)

    engine = get_engine()

    try:
        with engine.begin() as connection:
            result = connection.execute(
                INSERT_DATE_DIMENSION_SQL,
                rows,
            )

            inserted_count = result.rowcount

            if inserted_count < 0:
                raise RuntimeError(
                    "The database did not provide a valid inserted-row count."
                )

            return inserted_count

    finally:
        engine.dispose()


def load_customer_dimension():
    """
    Synchronize public customers into dw.dim_customer using SCD Type 2.

    Tracked attributes:
        customer_name, city, signup_source, email

    A changed customer receives a new surrogate key. Its previous
    current version is expired using the transaction observation time.

    Returns counts of inserted versions, expired versions, and
    unchanged customers.
    """

    engine = get_engine()

    inserted_versions = 0
    expired_versions = 0
    unchanged_customers = 0

    tracked_attributes = (
        "customer_name",
        "city",
        "signup_source",
        "email",
    )

    try:
        with engine.begin() as connection:

            # Serialize warehouse synchronization runs.
            connection.execute(text("""
                LOCK TABLE dw.dim_customer
                IN SHARE ROW EXCLUSIVE MODE
            """))

            observed_at = connection.execute(
                GET_OBSERVATION_TIMESTAMP_SQL
            ).scalar_one()

            source_customers = (
                connection.execute(
                    SELECT_SOURCE_CUSTOMERS_SQL
                )
                .mappings()
                .all()
            )

            current_customers = (
                connection.execute(
                    SELECT_CURRENT_CUSTOMERS_SQL
                )
                .mappings()
                .all()
            )

            current_by_customer_id = {
                customer["customer_id"]: customer
                for customer in current_customers
            }

            for source in source_customers:
                customer_id = source["customer_id"]

                current = current_by_customer_id.get(customer_id)

                if current is None:
                    connection.execute(
                        INSERT_CUSTOMER_VERSION_SQL,
                        {
                            **{
                                attribute: source[attribute]
                                for attribute in tracked_attributes
                            },
                            "customer_id": customer_id,
                            "observed_at": observed_at,
                        },
                    )

                    inserted_versions += 1
                    continue

                has_changed = any(
                    source[attribute] != current[attribute]
                    for attribute in tracked_attributes
                )

                if not has_changed:
                    unchanged_customers += 1
                    continue

                expired = connection.execute(
                    EXPIRE_CUSTOMER_VERSION_SQL,
                    {
                        "customer_key": current["customer_key"],
                        "observed_at": observed_at,
                    },
                )

                if expired.rowcount != 1:
                    raise RuntimeError(
                        "Expected exactly one current customer version "
                        f"to expire for customer_id={customer_id}."
                    )

                expired_versions += 1

                connection.execute(
                    INSERT_CUSTOMER_VERSION_SQL,
                    {
                        **{
                            attribute: source[attribute]
                            for attribute in tracked_attributes
                        },
                        "customer_id": customer_id,
                        "observed_at": observed_at,
                    },
                )

                inserted_versions += 1

        return {
            "inserted_versions": inserted_versions,
            "expired_versions": expired_versions,
            "unchanged_customers": unchanged_customers,
        }

    finally:
        engine.dispose()
