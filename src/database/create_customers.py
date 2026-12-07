from sqlalchemy import text

from src.database.connection import get_engine


def create_customers_table() -> None:
    """Create the customers table if it does not already exist."""

    engine = get_engine()

    create_table_query = text("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name VARCHAR(100) NOT NULL,
            city VARCHAR(100),
            signup_source VARCHAR(50),
            email VARCHAR(255)
        );
    """)

    try:
        with engine.begin() as connection:
            connection.execute(create_table_query)

        print("Customer table created successfully")

    finally:
        engine.dispose()


if __name__ == "__main__":
    create_customers_table()