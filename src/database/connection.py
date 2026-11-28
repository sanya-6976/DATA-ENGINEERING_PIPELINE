import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

load_dotenv()


def get_engine():
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host="localhost",
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.environ["POSTGRES_DB"],
    )

    return create_engine(
        database_url , 
        pool_pre_ping = True
    )