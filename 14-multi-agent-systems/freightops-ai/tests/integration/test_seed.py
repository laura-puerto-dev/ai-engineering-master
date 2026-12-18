from datetime import UTC, datetime

import psycopg
import pytest
from psycopg import sql

from freightops_ai.data.seed import seed_database
from tests.integration.helpers import insert_shipment_event

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("table_name", "expected_count"),
    [
        ("vehicles", 10),
        ("shipments", 5),
        ("shipment_events", 19),
        ("delivery_constraints", 6),
        ("shipment_exceptions", 5),
        ("action_audit_log", 0),
    ],
)
def test_seed_database_loads_expected_records(
    db_connection: psycopg.Connection,
    table_name: str,
    expected_count: int,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table_name)))

        assert cur.fetchone() == (expected_count,)


@pytest.mark.parametrize(
    ("table_name", "expected_count"),
    [
        ("vehicles", 10),
        ("shipments", 5),
        ("shipment_events", 19),
        ("delivery_constraints", 6),
        ("shipment_exceptions", 5),
        ("action_audit_log", 0),
    ],
)
def test_seed_database_does_not_duplicate_records(
    db_connection: psycopg.Connection,
    table_name: str,
    expected_count: int,
) -> None:
    seed_database(db_connection)
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table_name)))

        assert cur.fetchone() == (expected_count,)


def test_seed_database_preserves_vehicle_reassignment(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            UPDATE shipments
            SET vehicle_id = %s
            WHERE shipment_id = %s
            """,
            ("VEH-006", "SHP-1002"),
        )

        cur.execute(
            """
            UPDATE vehicles
            SET status = %s
            WHERE vehicle_id = %s
            """,
            ("IN_TRANSIT", "VEH-006"),
        )

    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT vehicle_id
            FROM shipments
            WHERE shipment_id = %s
            """,
            ("SHP-1002",),
        )
        assert cur.fetchone() == ("VEH-006",)

        cur.execute(
            """
            SELECT status
            FROM vehicles
            WHERE vehicle_id = %s
            """,
            ("VEH-006",),
        )
        assert cur.fetchone() == ("IN_TRANSIT",)


def test_seed_database_preserves_rescheduled_delivery(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    new_delivery_at = datetime(2027, 1, 11, 10, 0, tzinfo=UTC)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            UPDATE shipments
            SET planned_delivery_at = %s
            WHERE shipment_id = %s
            """,
            (new_delivery_at, "SHP-1001"),
        )

    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT planned_delivery_at
            FROM shipments
            WHERE shipment_id = %s
            """,
            ("SHP-1001",),
        )
        assert cur.fetchone() == (new_delivery_at,)


def test_seed_database_preserves_exception_status(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            UPDATE shipment_exceptions
            SET status = %s
            WHERE exception_id = %s
            """,
            ("ESCALATED", "EXC-1003"),
        )

    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT status
            FROM shipment_exceptions
            WHERE exception_id = %s
            """,
            ("EXC-1003",),
        )
        assert cur.fetchone() == ("ESCALATED",)


def test_seed_database_preserves_new_shipment_events(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    insert_shipment_event(
        db_connection,
        shipment_id="SHP-1002",
        event_type="MANUAL_UPDATE",
        event_at=datetime(2027, 1, 10, 12, 15, tzinfo=UTC),
        location="Teruel",
        description="Replacement vehicle requested",
        source="OPERATOR",
    )

    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM shipment_events")
        assert cur.fetchone() == (20,)

        cur.execute(
            """
            SELECT COUNT(*)
            FROM shipment_events
            WHERE shipment_id = %s
                AND description = %s
            """,
            ("SHP-1002", "Replacement vehicle requested"),
        )
        assert cur.fetchone() == (1,)


def test_delivery_delay_scenario(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                s.estimated_delivery_at > s.planned_delivery_at,
                e.exception_type,
                e.status
            FROM shipments AS s
            JOIN shipment_exceptions AS e
                ON e.shipment_id = s.shipment_id
            WHERE s.shipment_id = %s
            """,
            ("SHP-1001",),
        )

        assert cur.fetchall() == [(True, "DELIVERY_DELAY", "OPEN")]

        cur.execute(
            """
            SELECT
                dc.window_start_at,
                dc.window_end_at
            FROM delivery_constraints AS dc
            JOIN shipments AS s
                ON s.shipment_id = dc.shipment_id
            WHERE s.shipment_id = %s
                AND dc.allows_rescheduling = TRUE
                AND dc.requires_appointment = FALSE
                AND dc.window_start_at >= s.estimated_delivery_at
            """,
            ("SHP-1001",),
        )

        assert cur.fetchall() == [
            (
                datetime(2027, 1, 11, 8, 0, tzinfo=UTC),
                datetime(2027, 1, 11, 12, 0, tzinfo=UTC),
            )
        ]


def test_vehicle_breakdown_scenario(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                s.status,
                v.status,
                s.requires_refrigeration,
                s.estimated_delivery_at,
                e.exception_type,
                e.severity,
                e.status
            FROM shipments AS s
            JOIN vehicles AS v
                ON v.vehicle_id = s.vehicle_id
            JOIN shipment_exceptions AS e
                ON e.shipment_id = s.shipment_id
            WHERE s.shipment_id = %s
            """,
            ("SHP-1002",),
        )

        assert cur.fetchall() == [
            (
                "ON_HOLD",
                "BREAKDOWN",
                True,
                None,
                "VEHICLE_BREAKDOWN",
                "CRITICAL",
                "OPEN",
            )
        ]

        cur.execute(
            """
            SELECT candidate.vehicle_id
            FROM shipments AS s
            JOIN vehicles AS current_vehicle
                ON current_vehicle.vehicle_id = s.vehicle_id
            JOIN vehicles AS candidate
                ON candidate.current_location = current_vehicle.current_location
            WHERE s.shipment_id = %s
                AND candidate.status = 'AVAILABLE'
                AND candidate.capacity_kg >= s.weight_kg
                AND (
                    NOT s.requires_refrigeration
                    OR candidate.is_refrigerated
                )
                AND NOT EXISTS (
                    SELECT 1
                    FROM shipments AS active_shipment
                    WHERE active_shipment.vehicle_id = candidate.vehicle_id
                        AND active_shipment.status IN (
                            'PLANNED',
                            'IN_TRANSIT',
                            'ON_HOLD'
                        )
                )
            """,
            ("SHP-1002",),
        )

        assert cur.fetchall() == [("VEH-006",)]


def test_delivery_window_conflict_scenario(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                s.estimated_delivery_at > dc.window_end_at,
                dc.requires_appointment,
                dc.allows_rescheduling,
                e.exception_type,
                e.status
            FROM shipments AS s
            JOIN delivery_constraints AS dc
                ON dc.shipment_id = s.shipment_id
            JOIN shipment_exceptions AS e
                ON e.shipment_id = s.shipment_id
            WHERE s.shipment_id = %s
            """,
            ("SHP-1003",),
        )

        assert cur.fetchall() == [
            (
                True,
                True,
                False,
                "DELIVERY_WINDOW_CONFLICT",
                "OPEN",
            )
        ]


def test_missing_and_conflicting_information_scenario(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                s.estimated_delivery_at,
                v.current_location
            FROM shipments AS s
            JOIN vehicles AS v
                ON v.vehicle_id = s.vehicle_id
            WHERE s.shipment_id = %s
            """,
            ("SHP-1004",),
        )

        assert cur.fetchone() == (None, None)

        cur.execute(
            """
            SELECT source, location, event_at
            FROM shipment_events
            WHERE shipment_id = %s
                AND event_type = 'LOCATION_UPDATE'
            ORDER BY source
            """,
            ("SHP-1004",),
        )

        event_at = datetime(2027, 1, 10, 10, 0, tzinfo=UTC)

        assert cur.fetchall() == [
            ("DRIVER", "Ciudad Real", event_at),
            ("GPS", "Córdoba", event_at),
        ]

        cur.execute(
            """
            SELECT exception_type
            FROM shipment_exceptions
            WHERE shipment_id = %s
                AND status = 'OPEN'
            ORDER BY exception_type
            """,
            ("SHP-1004",),
        )

        assert cur.fetchall() == [
            ("CONFLICTING_INFORMATION",),
            ("MISSING_INFORMATION",),
        ]


def test_normal_operation_scenario(
    db_connection: psycopg.Connection,
) -> None:
    seed_database(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                s.status,
                v.status,
                s.estimated_delivery_at <= s.planned_delivery_at,
                s.estimated_delivery_at BETWEEN
                    dc.window_start_at AND dc.window_end_at
            FROM shipments AS s
            JOIN vehicles AS v
                ON v.vehicle_id = s.vehicle_id
            JOIN delivery_constraints AS dc
                ON dc.shipment_id = s.shipment_id
            WHERE s.shipment_id = %s
            """,
            ("SHP-1005",),
        )

        assert cur.fetchall() == [("IN_TRANSIT", "IN_TRANSIT", True, True)]

        cur.execute(
            """
            SELECT COUNT(*)
            FROM shipment_exceptions
            WHERE shipment_id = %s
            """,
            ("SHP-1005",),
        )

        assert cur.fetchone() == (0,)
