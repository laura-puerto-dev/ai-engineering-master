from importlib.resources import files
from typing import LiteralString, cast

import psycopg

from freightops_ai.data.database import get_connection


def seed_database(conn: psycopg.Connection) -> None:
    """Load synthetic logistics data using the provided connection."""
    seed = files("freightops_ai.data").joinpath("sql", "seed.sql").read_text(encoding="utf-8")

    with conn.cursor() as cur:
        # The seed is a trusted, bundled SQL resource.
        cur.execute(cast(LiteralString, seed))


if __name__ == "__main__":
    with get_connection() as conn:
        seed_database(conn)

    print("Synthetic logistics data loaded successfully.")
