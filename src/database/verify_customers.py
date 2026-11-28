from sqlalchemy import text 

from src.database.connection import get_engine

engine = get_engine()

with engine.connect() as connection:
    result = connection.execute(
        text("""
            SELECT
                COUNT(*) AS total_customers,
                COUNT(DISTINCT customer_id) AS unique_ids,
                COUNT(*) FILTER (
                    WHERE customer_name IS NULL
                ) AS missing_names
            FROM customers;
        """)
    )

row = result.mappings().one()

print("CUSTOMER DATA QUALITY REPORT")
print("----------------------------")
print(f"Total customers: {row['total_customers']}")
print(f"Unique customer IDs: {row['unique_ids']}")
print(f"Missing customer names: {row['missing_names']}")

engine.dispose()