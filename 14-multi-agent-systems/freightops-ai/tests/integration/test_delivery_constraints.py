from datetime import datetime, timedelta

import psycopg
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation, UniqueViolation

from tests.integration.helpers import (
    DELIVERY_AT,
    PICKUP_AT,
    insert_delivery_constraint,
    insert_shipment,
)


@pytest.mark.integration
def test_insert_valid_delivery_constraint(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    insert_delivery_constraint(
        db_connection,
        requires_appointment=True,
        allows_rescheduling=True,
        notes="Contact warehouse before delivery",
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                constraint_id,
                window_start_at,
                window_end_at,
                requires_appointment,
                allows_rescheduling,
                notes
            FROM delivery_constraints
            WHERE shipment_id = %s
            """,
            ("SHP-TEST-001",),
        )

        row = cur.fetchone()

        assert row is not None
        assert isinstance(row[0], int)
        assert row[1:] == (
            PICKUP_AT,
            DELIVERY_AT,
            True,
            True,
            "Contact warehouse before delivery",
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    "window_end_at",
    [
        PICKUP_AT,
        PICKUP_AT - timedelta(hours=1),
    ],
    ids=["equal_to_start", "before_start"],
)
def test_delivery_constraint_rejects_invalid_window(
    db_connection: psycopg.Connection,
    window_end_at: datetime,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_delivery_constraint(
            db_connection,
            window_end_at=window_end_at,
        )


@pytest.mark.integration
def test_delivery_constraint_rejects_nonexistent_shipment(
    db_connection: psycopg.Connection,
) -> None:
    with pytest.raises(ForeignKeyViolation):
        insert_delivery_constraint(
            db_connection,
            shipment_id="SHP-NONEXISTENT",
        )


@pytest.mark.integration
def test_delivery_constraint_rejects_duplicate_window(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_delivery_constraint(db_connection)

    with pytest.raises(UniqueViolation):
        insert_delivery_constraint(db_connection)


@pytest.mark.integration
def test_shipment_can_have_multiple_delivery_windows(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    insert_delivery_constraint(
        db_connection,
        window_start_at=PICKUP_AT,
        window_end_at=DELIVERY_AT,
        allows_rescheduling=True,
    )

    insert_delivery_constraint(
        db_connection,
        window_start_at=PICKUP_AT + timedelta(days=1),
        window_end_at=DELIVERY_AT + timedelta(days=1),
        allows_rescheduling=True,
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT window_start_at, window_end_at
            FROM delivery_constraints
            WHERE shipment_id = %s
            ORDER BY window_start_at
            """,
            ("SHP-TEST-001",),
        )

        assert cur.fetchall() == [
            (PICKUP_AT, DELIVERY_AT),
            (
                PICKUP_AT + timedelta(days=1),
                DELIVERY_AT + timedelta(days=1),
            ),
        ]
