import os

import psycopg
from dotenv import load_dotenv


def get_connection() -> psycopg.Connection:
    """Create a connection to the PostgreSQL database."""
    load_dotenv()

    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    )
