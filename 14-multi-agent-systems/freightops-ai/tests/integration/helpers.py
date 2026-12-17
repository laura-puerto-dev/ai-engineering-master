from datetime import UTC, datetime
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

PICKUP_AT = datetime(2027, 1, 10, 8, 0, tzinfo=UTC)
DELIVERY_AT = datetime(2027, 1, 10, 18, 0, tzinfo=UTC)


def insert_vehicle(
    conn: psycopg.Connection,
    *,
    vehicle_id: str = "VEH-TEST-001",
) -> None:
    """Insert a vehicle for integration tests."""
    with conn.cursor() as cur:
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
            (vehicle_id, "TRUCK", 12000, "AVAILABLE"),
        )


def insert_shipment(
    conn: psycopg.Connection,
    *,
    shipment_id: str = "SHP-TEST-001",
    vehicle_id: str | None = None,
    weight_kg: int = 5000,
    status: str = "PLANNED",
    planned_pickup_at: datetime = PICKUP_AT,
    planned_delivery_at: datetime = DELIVERY_AT,
) -> None:
    """Insert a shipment with configurable test data."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO shipments (
                shipment_id,
                vehicle_id,
                origin,
                destination,
                cargo_description,
                weight_kg,
                status,
                planned_pickup_at,
                planned_delivery_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                shipment_id,
                vehicle_id,
                "Teruel",
                "Madrid",
                "Industrial components",
                weight_kg,
                status,
                planned_pickup_at,
                planned_delivery_at,
            ),
        )


def insert_shipment_event(
    conn: psycopg.Connection,
    *,
    shipment_id: str = "SHP-TEST-001",
    event_type: str = "LOCATION_UPDATE",
    event_at: datetime = PICKUP_AT,
    location: str | None = "Teruel",
    description: str = "Vehicle location updated",
    source: str = "GPS",
) -> None:
    """Insert a shipment event with configurable test data."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO shipment_events (
                shipment_id,
                event_type,
                event_at,
                location,
                description,
                source
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                shipment_id,
                event_type,
                event_at,
                location,
                description,
                source,
            ),
        )


def insert_delivery_constraint(
    conn: psycopg.Connection,
    *,
    shipment_id: str = "SHP-TEST-001",
    window_start_at: datetime = PICKUP_AT,
    window_end_at: datetime = DELIVERY_AT,
    requires_appointment: bool = False,
    allows_rescheduling: bool = False,
    notes: str | None = None,
) -> None:
    """Insert a delivery constraint with configurable test data."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO delivery_constraints (
                shipment_id,
                window_start_at,
                window_end_at,
                requires_appointment,
                allows_rescheduling,
                notes
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                shipment_id,
                window_start_at,
                window_end_at,
                requires_appointment,
                allows_rescheduling,
                notes,
            ),
        )


def insert_shipment_exception(
    conn: psycopg.Connection,
    *,
    exception_id: str = "EXC-TEST-001",
    shipment_id: str = "SHP-TEST-001",
    exception_type: str = "DELIVERY_DELAY",
    severity: str = "HIGH",
    status: str = "OPEN",
    description: str = "Estimated delivery exceeds planned delivery",
    detected_at: datetime = PICKUP_AT,
    resolved_at: datetime | None = None,
) -> None:
    """Insert a shipment exception with configurable test data."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO shipment_exceptions (
                exception_id,
                shipment_id,
                exception_type,
                severity,
                status,
                description,
                detected_at,
                resolved_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                exception_id,
                shipment_id,
                exception_type,
                severity,
                status,
                description,
                detected_at,
                resolved_at,
            ),
        )


def insert_action(
    conn: psycopg.Connection,
    *,
    shipment_id: str = "SHP-TEST-001",
    exception_id: str | None = None,
    workflow_id: str = "WF-TEST-001",
    action_type: str = "REASSIGN_VEHICLE",
    status: str = "PENDING_APPROVAL",
    parameters: Any = None,
    reasoning: str = "Replace the vehicle due to a breakdown",
    idempotency_key: str = "ACTION-TEST-001",
    reviewed_by: str | None = None,
    reviewed_at: datetime | None = None,
    review_notes: str | None = None,
    executed_at: datetime | None = None,
    result: dict[str, Any] | None = None,
    error_message: str | None = None,
) -> None:
    """Insert an action audit record with configurable test data."""
    if parameters is None:
        parameters = {"vehicle_id": "VEH-TEST-002"}

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO action_audit_log (
                shipment_id,
                exception_id,
                workflow_id,
                action_type,
                status,
                parameters,
                reasoning,
                idempotency_key,
                reviewed_by,
                reviewed_at,
                review_notes,
                executed_at,
                result,
                error_message
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s
            )
            """,
            (
                shipment_id,
                exception_id,
                workflow_id,
                action_type,
                status,
                Jsonb(parameters),
                reasoning,
                idempotency_key,
                reviewed_by,
                reviewed_at,
                review_notes,
                executed_at,
                Jsonb(result) if result is not None else None,
                error_message,
            ),
        )
