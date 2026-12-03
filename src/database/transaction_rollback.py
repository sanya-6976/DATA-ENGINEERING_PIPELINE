from sqlalchemy import text

from src.database.connection import get_engine


# Create the database engine using centralized settings.
engine = get_engine()

try:
    # Start a transaction.
    # If any operation fails, all changes are rolled back.
    with engine.begin() as connection:

        # Task 1: Insert a temporary customer.
        connection.execute(
            text("""
                INSERT INTO customers
                    (customer_id, customer_name, city, signup_source)
                VALUES
                    (99, 'Temporary Customer', 'Delhi', 'Test')
            """)
        )

        # Task 2: Update an existing customer's city.
        connection.execute(
            text("""
                UPDATE customers
                SET city = 'Rollback City'
                WHERE customer_id = 1
            """)
        )

        # Task 3: Deliberately trigger a database error.
        connection.execute(
            text("INSERT INTO unknown_table VALUES (1)")
        )

except Exception as error:
    print("Transaction failed.")
    print("Error type:", type(error).__name__)

finally:
    # Release database resources.
    engine.dispose()