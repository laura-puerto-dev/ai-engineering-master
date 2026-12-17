from datetime import datetime, timedelta

import psycopg
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation, UniqueViolation

from tests.integration.helpers import PICKUP_AT, insert_shipment, insert_vehicle


@pytest.mark.integration
def test_insert_valid_shipment(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                origin,
                destination,
                weight_kg,
                status,
                requires_refrigeration,
                vehicle_id
            FROM shipments
            WHERE shipment_id = %s
            """,
            ("SHP-TEST-001",),
        )

        assert cur.fetchone() == (
            "Teruel",
            "Madrid",
            5000,
            "PLANNED",
            False,
            None,
        )


@pytest.mark.integration
@pytest.mark.parametrize("weight_kg", [0, -100])
def test_shipment_rejects_invalid_weight(
    db_connection: psycopg.Connection,
    weight_kg: int,
) -> None:
    with pytest.raises(CheckViolation):
        insert_shipment(db_connection, weight_kg=weight_kg)


@pytest.mark.integration
@pytest.mark.parametrize(
    "planned_delivery_at",
    [
        PICKUP_AT,
        PICKUP_AT - timedelta(hours=1),
    ],
    ids=["equal_to_pickup", "before_pickup"],
)
def test_shipment_rejects_invalid_delivery_date(
    db_connection: psycopg.Connection,
    planned_delivery_at: datetime,
) -> None:
    with pytest.raises(CheckViolation):
        insert_shipment(
            db_connection,
            planned_delivery_at=planned_delivery_at,
        )


@pytest.mark.integration
def test_shipment_rejects_invalid_status(
    db_connection: psycopg.Connection,
) -> None:
    with pytest.raises(CheckViolation):
        insert_shipment(db_connection, status="DELAYED")


@pytest.mark.integration
def test_shipment_rejects_nonexistent_vehicle(
    db_connection: psycopg.Connection,
) -> None:
    with pytest.raises(ForeignKeyViolation):
        insert_shipment(
            db_connection,
            vehicle_id="VEH-NONEXISTENT",
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    "first_status",
    ["PLANNED", "IN_TRANSIT", "ON_HOLD"],
)
def test_vehicle_cannot_have_multiple_active_shipments(
    db_connection: psycopg.Connection,
    first_status: str,
) -> None:
    insert_vehicle(db_connection)

    insert_shipment(
        db_connection,
        shipment_id="SHP-TEST-001",
        vehicle_id="VEH-TEST-001",
        status=first_status,
    )

    with pytest.raises(UniqueViolation):
        insert_shipment(
            db_connection,
            shipment_id="SHP-TEST-002",
            vehicle_id="VEH-TEST-001",
            status="PLANNED",
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    "historical_status",
    ["DELIVERED", "CANCELLED"],
)
def test_vehicle_can_be_reused_after_historical_shipment(
    db_connection: psycopg.Connection,
    historical_status: str,
) -> None:
    insert_vehicle(db_connection)

    insert_shipment(
        db_connection,
        shipment_id="SHP-TEST-001",
        vehicle_id="VEH-TEST-001",
        status=historical_status,
    )

    insert_shipment(
        db_connection,
        shipment_id="SHP-TEST-002",
        vehicle_id="VEH-TEST-001",
        status="PLANNED",
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM shipments
            WHERE vehicle_id = %s
            """,
            ("VEH-TEST-001",),
        )

        assert cur.fetchone() == (2,)


@pytest.mark.integration
def test_multiple_shipments_can_have_no_assigned_vehicle(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(
        db_connection,
        shipment_id="SHP-TEST-001",
    )

    insert_shipment(
        db_connection,
        shipment_id="SHP-TEST-002",
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM shipments
            WHERE vehicle_id IS NULL
                AND shipment_id IN (%s, %s)
            """,
            ("SHP-TEST-001", "SHP-TEST-002"),
        )

        assert cur.fetchone() == (2,)
