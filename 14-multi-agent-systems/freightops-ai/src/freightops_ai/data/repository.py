from decimal import Decimal

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from freightops_ai.data.models import (
    DeliveryConstraint,
    Shipment,
    ShipmentEvent,
    ShipmentException,
    Vehicle,
    VehicleStatus,
)

DEFAULT_VEHICLE_SEARCH_LIMIT = 20
MAX_VEHICLE_SEARCH_LIMIT = 100


def get_shipment(
    conn: psycopg.Connection,
    shipment_id: str,
) -> Shipment | None:
    """Retrieve a shipment by its unique identifier."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT
                shipment_id,
                vehicle_id,
                origin,
                destination,
                cargo_description,
                weight_kg,
                requires_refrigeration,
                status,
                planned_pickup_at,
                planned_delivery_at,
                estimated_delivery_at,
                actual_delivery_at,
                created_at,
                updated_at
            FROM shipments
            WHERE shipment_id = %s
            """,
            (shipment_id,),
        )

        row = cur.fetchone()

    if row is None:
        return None

    return Shipment.model_validate(row)


def get_vehicle(
    conn: psycopg.Connection,
    vehicle_id: str,
) -> Vehicle | None:
    """Retrieve a vehicle by its unique identifier."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT
                vehicle_id,
                vehicle_type,
                capacity_kg,
                is_refrigerated,
                status,
                current_location,
                updated_at
            FROM vehicles
            WHERE vehicle_id = %s
            """,
            (vehicle_id,),
        )

        row = cur.fetchone()

    if row is None:
        return None

    return Vehicle.model_validate(row)


def get_shipment_events(
    conn: psycopg.Connection,
    shipment_id: str,
) -> list[ShipmentEvent]:
    """Retrieve shipment events ordered from newest to oldest."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT
                event_id,
                shipment_id,
                event_type,
                event_at,
                location,
                description,
                source,
                created_at
            FROM shipment_events
            WHERE shipment_id = %s
            ORDER BY event_at DESC, event_id DESC
            """,
            (shipment_id,),
        )

        rows = cur.fetchall()

    return [ShipmentEvent.model_validate(row) for row in rows]


def get_delivery_constraints(
    conn: psycopg.Connection,
    shipment_id: str,
) -> list[DeliveryConstraint]:
    """Retrieve authorized delivery windows ordered chronologically."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT
                constraint_id,
                shipment_id,
                window_start_at,
                window_end_at,
                requires_appointment,
                allows_rescheduling,
                notes,
                created_at,
                updated_at
            FROM delivery_constraints
            WHERE shipment_id = %s
            ORDER BY window_start_at, window_end_at
            """,
            (shipment_id,),
        )

        rows = cur.fetchall()

    return [DeliveryConstraint.model_validate(row) for row in rows]


def get_shipment_exceptions(
    conn: psycopg.Connection,
    shipment_id: str,
) -> list[ShipmentException]:
    """Retrieve shipment exceptions ordered from newest to oldest."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT
                exception_id,
                shipment_id,
                exception_type,
                severity,
                status,
                description,
                detected_at,
                resolved_at,
                created_at,
                updated_at
            FROM shipment_exceptions
            WHERE shipment_id = %s
            ORDER BY detected_at DESC, exception_id DESC
            """,
            (shipment_id,),
        )

        rows = cur.fetchall()

    return [ShipmentException.model_validate(row) for row in rows]


def search_vehicles(
    conn: psycopg.Connection,
    *,
    status: VehicleStatus | None = None,
    location: str | None = None,
    min_capacity_kg: Decimal | None = None,
    is_refrigerated: bool | None = None,
    unassigned_only: bool = False,
    limit: int = DEFAULT_VEHICLE_SEARCH_LIMIT,
    offset: int = 0,
) -> list[Vehicle]:
    """Search vehicles using optional filters and deterministic pagination."""
    if not 1 <= limit <= MAX_VEHICLE_SEARCH_LIMIT:
        raise ValueError(f"Limit must be between 1 and {MAX_VEHICLE_SEARCH_LIMIT}.")

    if offset < 0:
        raise ValueError("Offset must be non-negative.")

    if min_capacity_kg is not None and (not min_capacity_kg.is_finite() or min_capacity_kg <= 0):
        raise ValueError("Minimum capacity must be finite and positive.")

    conditions: list[sql.SQL] = []
    params: list[str | Decimal | bool | int] = []

    if status is not None:
        conditions.append(sql.SQL("v.status = %s"))
        params.append(status.value)

    if location is not None:
        conditions.append(sql.SQL("v.current_location = %s"))
        params.append(location)

    if min_capacity_kg is not None:
        conditions.append(sql.SQL("v.capacity_kg >= %s"))
        params.append(min_capacity_kg)

    if is_refrigerated is not None:
        conditions.append(sql.SQL("v.is_refrigerated = %s"))
        params.append(is_refrigerated)

    if unassigned_only:
        conditions.append(
            sql.SQL(
                """
                NOT EXISTS (
                    SELECT 1
                    FROM shipments AS s
                    WHERE s.vehicle_id = v.vehicle_id
                      AND s.status IN ('PLANNED', 'IN_TRANSIT', 'ON_HOLD')
                )
                """
            )
        )

    query = sql.SQL(
        """
        SELECT
            v.vehicle_id,
            v.vehicle_type,
            v.capacity_kg,
            v.is_refrigerated,
            v.status,
            v.current_location,
            v.updated_at
        FROM vehicles AS v
        """
    )

    if conditions:
        query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conditions)

    query += sql.SQL(
        """
        ORDER BY v.vehicle_id
        LIMIT %s OFFSET %s
        """
    )

    params.extend([limit, offset])

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, params)
        rows = cur.fetchall()

    return [Vehicle.model_validate(row) for row in rows]
