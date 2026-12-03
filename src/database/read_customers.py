from sqlalchemy import text

from src.database.connection import get_engine


# Create the database engine using centralized settings.
engine = get_engine()

try:
    # Open a database connection.
    with engine.connect() as connection:

        # Fetch all customers in ascending ID order.
        result = connection.execute(
            text("""
                SELECT customer_id, customer_name, city, signup_source
                FROM customers
                ORDER BY customer_id;
            """)
        )

        # Print each database row as a dictionary.
        for customer in result.mappings():
            print(dict(customer))

finally:
    # Release database connection pool resources.
    engine.dispose()