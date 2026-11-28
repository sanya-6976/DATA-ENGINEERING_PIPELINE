
import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

# Load database credentials from the project's .env file
load_dotenv()

# Read configuration from environment variables
database_url = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host="localhost",
    port=int(os.getenv("POSTGRES_PORT", "5432")),
    database=os.environ["POSTGRES_DB"],
)

# Create a SQLAlchemy engine
engine = create_engine(
    database_url,
    pool_pre_ping=True,
)

# Connect and execute a real SQL query
with engine.connect() as connection:
    result = connection.execute(
        text("""
            SELECT
                current_database() AS database_name,
                current_user AS connected_user,
                version() AS postgres_version;
        """)
    )

    row = result.mappings().one()

    print("Database connection successful!")
    print(f"Database: {row['database_name']}")
    print(f"User: {row['connected_user']}")
    print(f"PostgreSQL: {row['postgres_version']}")

# Release engine resources
engine.dispose()
