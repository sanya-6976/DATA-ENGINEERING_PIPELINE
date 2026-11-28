from sqlalchemy import text 

from src.database.connection import get_engine

engine = get_engine()

with engine.connect() as connection:
    result = connection.execute(
        text("SELECT current_database(), current_user;")
    )
    database_name , username = result.one()

    print("Reusable connection successful!")
    print(f"Database: {database_name}")
    print(f"User: {username}")

engine.dispose()