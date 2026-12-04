
from sqlalchemy import  text

from src.database.connection import get_engine

engine = get_engine()

create_table_query = text("""

CREATE TABLE IF NOT EXISTS customers (
customer_id INTEGER PRIMARY KEY , 
customer_name VARCHAR(100) NOT NULL , 
city VARCHAR(100) , 
signup_source VARCHAR(50),
email VARCHAR(255)
);
""")

with engine.begin() as connection:
    connection.execute(create_table_query)

print("Customer table created successfully")

engine.dispose()