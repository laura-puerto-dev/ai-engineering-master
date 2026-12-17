import os

import pytest

from freightops_ai.data.database import get_connection


@pytest.mark.integration
def test_database_connection() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)

        cur.execute("SELECT current_database()")
        assert cur.fetchone() == (os.environ["POSTGRES_TEST_DB"],)
