import psycopg
import pytest
from psycopg.errors import CheckViolation


@pytest.mark.integration
def test_insert_valid_vehicle(db_connection: psycopg.Connection) -> None:
    with db_connection.cursor() as cur:
        cur.execute(
            """
            INSERT INTO vehicles (
                vehicle_id,
                vehicle_type,
                capacity_kg,
                status
            )
            VALUES (%s, %s, %s, %s)
            """,
            ("VEH-TEST-001", "TRUCK", 12000, "AVAILABLE"),
        )

        cur.execute(
            """
            SELECT vehicle_type, capacity_kg, status, is_refrigerated
            FROM vehicles
            WHERE vehicle_id = %s
            """,
            ("VEH-TEST-001",),
        )

        assert cur.fetchone() == ("TRUCK", 12000, "AVAILABLE", False)


@pytest.mark.integration
@pytest.mark.parametrize("capacity_kg", [0, -100])
def test_vehicle_rejects_invalid_capacity(
    db_connection: psycopg.Connection,
    capacity_kg: int,
) -> None:
    with db_connection.cursor() as cur, pytest.raises(CheckViolation):
        cur.execute(
            """
            INSERT INTO vehicles (
                vehicle_id,
                vehicle_type,
                capacity_kg,
                status
            )
            VALUES (%s, %s, %s, %s)
            """,
            ("VEH-TEST-001", "TRUCK", capacity_kg, "AVAILABLE"),
        )


@pytest.mark.integration
def test_vehicle_rejects_invalid_status(
    db_connection: psycopg.Connection,
) -> None:
    with db_connection.cursor() as cur, pytest.raises(CheckViolation):
        cur.execute(
            """
            INSERT INTO vehicles (
                vehicle_id,
                vehicle_type,
                capacity_kg,
                status
            )
            VALUES (%s, %s, %s, %s)
            """,
            ("VEH-TEST-001", "TRUCK", 12000, "UNKNOWN"),
        )
