from datetime import timedelta

import psycopg
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation

from tests.integration.helpers import (
    PICKUP_AT,
    insert_shipment,
    insert_shipment_event,
)


@pytest.mark.integration
def test_insert_valid_shipment_event(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_shipment_event(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                event_id,
                event_type,
                event_at,
                location,
                description,
                source
            FROM shipment_events
            WHERE shipment_id = %s
            """,
            ("SHP-TEST-001",),
        )

        row = cur.fetchone()

        assert row is not None
        assert isinstance(row[0], int)
        assert row[1:] == (
            "LOCATION_UPDATE",
            PICKUP_AT,
            "Teruel",
            "Vehicle location updated",
            "GPS",
        )


@pytest.mark.integration
def test_shipment_event_rejects_invalid_event_type(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_shipment_event(
            db_connection,
            event_type="UNKNOWN",
        )


@pytest.mark.integration
def test_shipment_event_rejects_nonexistent_shipment(
    db_connection: psycopg.Connection,
) -> None:
    with pytest.raises(ForeignKeyViolation):
        insert_shipment_event(
            db_connection,
            shipment_id="SHP-NONEXISTENT",
        )


@pytest.mark.integration
def test_shipment_can_have_multiple_events(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    insert_shipment_event(
        db_connection,
        event_type="PICKUP_COMPLETED",
        description="Shipment picked up",
        event_at=PICKUP_AT,
    )

    insert_shipment_event(
        db_connection,
        event_type="LOCATION_UPDATE",
        description="Vehicle location updated",
        event_at=PICKUP_AT + timedelta(hours=2),
    )

    insert_shipment_event(
        db_connection,
        event_type="DELAY_REPORTED",
        description="Traffic congestion reported",
        event_at=PICKUP_AT + timedelta(hours=3),
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT event_type
            FROM shipment_events
            WHERE shipment_id = %s
            ORDER BY event_at DESC
            """,
            ("SHP-TEST-001",),
        )

        assert cur.fetchall() == [
            ("DELAY_REPORTED",),
            ("LOCATION_UPDATE",),
            ("PICKUP_COMPLETED",),
        ]
