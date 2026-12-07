from sqlalchemy import text

from src.database.connection import get_engine


def insert_customers() -> None:
    """Insert sample customers without duplicating existing IDs."""

    customers = [
        {
            "customer_id": 1,
            "customer_name": "Aditi Sharma",
            "city": "Delhi",
            "signup_source": "Website",
        },
        {
            "customer_id": 2,
            "customer_name": "Rahul Verma",
            "city": "Mumbai",
            "signup_source": "Referral",
        },
        {
            "customer_id": 3,
            "customer_name": "Priya Singh",
            "city": "Bengaluru",
            "signup_source": "Advertisement",
        },
    ]

    insert_query = text("""
        INSERT INTO customers (
            customer_id,
            customer_name,
            city,
            signup_source
        )
        VALUES (
            :customer_id,
            :customer_name,
            :city,
            :signup_source
        )
        ON CONFLICT (customer_id) DO NOTHING;
    """)

    engine = get_engine()

    try:
        with engine.begin() as connection:
            result = connection.execute(insert_query, customers)
            inserted_records = result.rowcount

        print(f"Inserted {inserted_records} new customer records.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    insert_customers()