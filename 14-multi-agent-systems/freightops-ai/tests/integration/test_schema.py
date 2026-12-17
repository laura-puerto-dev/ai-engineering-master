import pytest

from freightops_ai.data.database import get_connection, initialize_database

EXPECTED_TABLES = {
    "vehicles",
    "shipments",
    "shipment_events",
    "delivery_constraints",
    "shipment_exceptions",
    "action_audit_log",
}


@pytest.mark.integration
def test_initialize_database_creates_expected_tables() -> None:
    initialize_database()

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
                AND table_type = 'BASE TABLE'
            """
        )
        actual_tables = {row[0] for row in cur.fetchall()}

    assert actual_tables == EXPECTED_TABLES


@pytest.mark.integration
def test_initialize_database_is_repeatable() -> None:
    initialize_database()
    initialize_database()

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = 'public'
                AND table_type = 'BASE TABLE'
            """
        )

        assert cur.fetchone() == (len(EXPECTED_TABLES),)
