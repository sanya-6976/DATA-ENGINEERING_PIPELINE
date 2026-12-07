from sqlalchemy import text

from src.database.connection import get_engine


def read_customers() -> None:
    """Read all customers in ascending customer ID order."""

    engine = get_engine()

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT customer_id, customer_name, city, signup_source
                    FROM customers
                    ORDER BY customer_id;
                """)
            )

            for customer in result.mappings():
                print(dict(customer))

    finally:
        engine.dispose()


if __name__ == "__main__":
    read_customers()