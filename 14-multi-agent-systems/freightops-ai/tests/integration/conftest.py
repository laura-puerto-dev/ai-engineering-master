import os
from collections.abc import Iterator

import psycopg
import pytest
from dotenv import load_dotenv
from psycopg import sql

from freightops_ai.data.database import get_connection, initialize_database


@pytest.fixture(scope="session")
def prepare_test_database() -> None:
    """Create the dedicated test database if it does not exist."""
    load_dotenv()

    test_db = os.environ["POSTGRES_TEST_DB"]
    development_db = os.environ["POSTGRES_DB"]

    if test_db == development_db or test_db in {
        "postgres",
        "template0",
        "template1",
    }:
        pytest.fail("An invalid test database has been configured.")

    with (
        psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=os.environ["POSTGRES_PORT"],
            dbname="postgres",
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=5,
            autocommit=True,
        ) as conn,
        conn.cursor() as cur,
    ):
        cur.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (test_db,),
        )

        if cur.fetchone() is None:
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(test_db)))


@pytest.fixture(autouse=True)
def use_test_database(
    monkeypatch: pytest.MonkeyPatch,
    prepare_test_database: None,
) -> None:
    """Redirect integration tests to the dedicated test database."""
    monkeypatch.setenv(
        "POSTGRES_DB",
        os.environ["POSTGRES_TEST_DB"],
    )


@pytest.fixture
def db_connection(use_test_database: None) -> Iterator[psycopg.Connection]:
    """Provide a database connection and roll back changes after each test."""
    initialize_database()

    conn = get_connection()

    try:
        yield conn
    finally:
        try:
            conn.rollback()
        finally:
            conn.close()
