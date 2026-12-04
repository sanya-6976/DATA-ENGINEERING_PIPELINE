from sqlalchemy import text

from src.database.connection import get_engine

# Create the database engine using centralized settings.
engine = get_engine()

try:
    # parameterized sql query
    update_query = text(
        """
        UPDATE customers
        SET city = :city
        WHERE customer_id = :customer_id
        """
    )

    # Execute the update inside a transaction.
    with engine.begin() as connection:
        result = connection.execute(
            update_query,
            {
                "city": "New Delhi",
                "customer_id": 1,
            },
        )

    # Capture the number of affected records.
    updated_records = result.rowcount

    # This runs after the transaction commits successfully.
    print(f"Updated records: {updated_records}")

finally:
    # Always release database resources.
    engine.dispose()
