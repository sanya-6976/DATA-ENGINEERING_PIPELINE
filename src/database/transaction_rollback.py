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

engine = create_engine(database_url , pool_pre_ping =True)

# image a pipline we are performing 3 tasks
try:
    with engine.begin() as connection:
        connection.execute(
            text("""
INSERT INTO customers
                (customer_id, customer_name, city, signup_source)
                VALUES (99, 'Temporary Customer', 'Delhi', 'Test')
""")

)
        connection.execute(
    text("""
UPDATE customers
                SET city = 'Rollback City'
                WHERE customer_id = 1
""")
)

# Deliberately cause a database error
    connection.execute(
            text("INSERT INTO unknown_table VALUES (1)")
        )

except Exception as error:
    print("Transaction failed.")
    print("Error type:", type(error).__name__)

finally:
    engine.dispose()
