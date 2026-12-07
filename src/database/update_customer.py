from sqlalchemy import text

from src.database.connection import get_engine


def update_customer() -> None:
    """Update the city for customer ID 1."""

    update_query = text("""
        UPDATE customers
        SET city = :city
        WHERE customer_id = :customer_id
    """)

    engine = get_engine()

    try:
        with engine.begin() as connection:
            result = connection.execute(
                update_query,
                {
                    "city": "New Delhi",
                    "customer_id": 1,
                },
            )

            updated_records = result.rowcount

        print(f"Updated records: {updated_records}")

    finally:
        engine.dispose()


if __name__ == "__main__":
    update_customer()