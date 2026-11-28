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

engine = create_engine(database_url , pool_pre_ping = True)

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

engine.dispose()

