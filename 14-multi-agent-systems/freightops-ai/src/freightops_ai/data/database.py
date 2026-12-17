import os
from importlib.resources import files
from typing import LiteralString, cast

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


def initialize_database() -> None:
    """Initialize the PostgreSQL database schema."""
    schema = files("freightops_ai.data").joinpath("sql", "schema.sql").read_text(encoding="utf-8")

    with get_connection() as conn, conn.cursor() as cur:
        # The schema is a trusted, bundled SQL resource.
        cur.execute(cast(LiteralString, schema))


if __name__ == "__main__":
    initialize_database()
    print("Database schema initialized successfully.")
