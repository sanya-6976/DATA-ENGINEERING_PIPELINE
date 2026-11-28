import os 

from dotenv import load_dotenv 
from sqlalchemy import URL , create_engine , text 

load_dotenv()

database_url = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host="localhost",
    port=int(os.getenv("POSTGRES_PORT", "5432")),
    database=os.environ["POSTGRES_DB"],
)

engine = create_engine(database_url , pool_pre_ping=True)

update_query = text("""
UPDATE customers 
SET city = :city 
WHERE customer_id = :customer_id
""")

with engine.begin() as connection: 
    result = connection.execute(
        update_query ,
        {
            "city": "New Delhi",
            "customer_id": 1,
        },
    )
print(f"Updated records: {result.rowcount}")

engine.dispose()