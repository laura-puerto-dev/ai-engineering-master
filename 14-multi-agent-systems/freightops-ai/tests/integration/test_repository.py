from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import psycopg
import pytest

from freightops_ai.data.models import (
    DeliveryConstraint,
    ExceptionSeverity,
    ExceptionStatus,
    Shipment,
    ShipmentEvent,
    ShipmentEventType,
    ShipmentException,
    ShipmentExceptionType,
    ShipmentStatus,
    Vehicle,
    VehicleStatus,
)
from freightops_ai.data.repository import (
    MAX_VEHICLE_SEARCH_LIMIT,
    get_delivery_constraints,
    get_shipment,
    get_shipment_events,
    get_shipment_exceptions,
    get_vehicle,
    search_vehicles,
)
from freightops_ai.data.seed import seed_database
from tests.integration.helpers import (
    DELIVERY_AT,
    PICKUP_AT,
    insert_delivery_constraint,
    insert_shipment,
    insert_shipment_event,
    insert_shipment_exception,
    insert_vehicle,
)

pytestmark = pytest.mark.integration


@pytest.fixture
def seeded_connection(
    db_connection: psycopg.Connection,
) -> psycopg.Connection:
    """Provide a database connection populated with synthetic logistics data."""
    seed_database(db_connection)
    return db_connection


def test_get_shipment_returns_existing_shipment(
    db_connection: psycopg.Connection,
) -> None:
    insert_vehicle(db_connection)
    insert_shipment(db_connection, vehicle_id="VEH-TEST-001")

    shipment = get_shipment(db_connection, "SHP-TEST-001")

    assert isinstance(shipment, Shipment)
    assert shipment.shipment_id == "SHP-TEST-001"
    assert shipment.vehicle_id == "VEH-TEST-001"
    assert shipment.origin == "Teruel"
    assert shipment.destination == "Madrid"
    assert shipment.cargo_description == "Industrial components"
    assert isinstance(shipment.weight_kg, Decimal)
    assert shipment.weight_kg == Decimal("5000.00")
    assert shipment.requires_refrigeration is False
    assert shipment.status is ShipmentStatus.PLANNED
    assert shipment.planned_pickup_at == PICKUP_AT
    assert shipment.planned_delivery_at == DELIVERY_AT
    assert shipment.estimated_delivery_at is None
    assert shipment.actual_delivery_at is None

    for timestamp in (shipment.created_at, shipment.updated_at):
        assert isinstance(timestamp, datetime)
        assert timestamp.utcoffset() is not None


def test_get_shipment_returns_none_for_unknown_shipment(
    db_connection: psycopg.Connection,
) -> None:
    shipment = get_shipment(db_connection, "SHP-NONEXISTENT")

    assert shipment is None


def test_get_shipment_preserves_null_fields(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    shipment = get_shipment(db_connection, "SHP-TEST-001")

    assert shipment is not None
    assert shipment.vehicle_id is None
    assert shipment.estimated_delivery_at is None
    assert shipment.actual_delivery_at is None


def test_get_shipment_treats_malicious_identifier_as_data(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    malicious_id = "' OR '1'='1"

    shipment = get_shipment(db_connection, malicious_id)

    assert shipment is None

    existing_shipment = get_shipment(db_connection, "SHP-TEST-001")

    assert existing_shipment is not None
    assert existing_shipment.shipment_id == "SHP-TEST-001"


def test_get_vehicle_returns_existing_vehicle(
    db_connection: psycopg.Connection,
) -> None:
    insert_vehicle(db_connection)

    vehicle = get_vehicle(db_connection, "VEH-TEST-001")

    assert isinstance(vehicle, Vehicle)
    assert vehicle.vehicle_id == "VEH-TEST-001"
    assert vehicle.vehicle_type == "TRUCK"
    assert isinstance(vehicle.capacity_kg, Decimal)
    assert vehicle.capacity_kg == Decimal("12000.00")
    assert vehicle.is_refrigerated is False
    assert vehicle.status is VehicleStatus.AVAILABLE
    assert vehicle.current_location is None
    assert isinstance(vehicle.updated_at, datetime)
    assert vehicle.updated_at.utcoffset() is not None


def test_get_vehicle_returns_none_for_unknown_vehicle(
    db_connection: psycopg.Connection,
) -> None:
    vehicle = get_vehicle(db_connection, "VEH-NONEXISTENT")

    assert vehicle is None


def test_get_vehicle_returns_unavailable_vehicle_with_unknown_location(
    db_connection: psycopg.Connection,
) -> None:
    insert_vehicle(db_connection)

    db_connection.execute(
        """
        UPDATE vehicles
        SET status = %s,
            current_location = NULL,
            is_refrigerated = TRUE
        WHERE vehicle_id = %s
        """,
        ("BREAKDOWN", "VEH-TEST-001"),
    )

    vehicle = get_vehicle(db_connection, "VEH-TEST-001")

    assert vehicle is not None
    assert vehicle.status is VehicleStatus.BREAKDOWN
    assert vehicle.current_location is None
    assert vehicle.is_refrigerated is True


def test_get_shipment_events_returns_only_requested_shipment_events(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_shipment(db_connection, shipment_id="SHP-TEST-002")

    insert_shipment_event(db_connection)
    insert_shipment_event(
        db_connection,
        shipment_id="SHP-TEST-002",
    )

    events = get_shipment_events(db_connection, "SHP-TEST-001")

    assert len(events) == 1

    event = events[0]

    assert isinstance(event, ShipmentEvent)
    assert isinstance(event.event_id, int)
    assert event.shipment_id == "SHP-TEST-001"
    assert event.event_type is ShipmentEventType.LOCATION_UPDATE
    assert event.event_at == PICKUP_AT
    assert event.location == "Teruel"
    assert event.description == "Vehicle location updated"
    assert event.source == "GPS"
    assert isinstance(event.created_at, datetime)
    assert event.created_at.utcoffset() is not None


def test_get_shipment_events_returns_deterministically_ordered_events(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    shared_event_at = datetime(2027, 1, 10, 10, 0, tzinfo=UTC)
    latest_event_at = datetime(2027, 1, 10, 11, 0, tzinfo=UTC)

    insert_shipment_event(
        db_connection,
        event_at=latest_event_at,
        event_type="MANUAL_UPDATE",
        location=None,
        description="Current location could not be verified",
        source="OPERATOR",
    )
    insert_shipment_event(
        db_connection,
        event_at=shared_event_at,
        location="Cordoba",
        source="GPS",
    )
    insert_shipment_event(
        db_connection,
        event_at=shared_event_at,
        location="Ciudad Real",
        source="DRIVER",
    )

    events = get_shipment_events(db_connection, "SHP-TEST-001")

    assert len(events) == 3
    assert [event.event_at for event in events] == [
        latest_event_at,
        shared_event_at,
        shared_event_at,
    ]
    assert [event.source for event in events] == [
        "OPERATOR",
        "DRIVER",
        "GPS",
    ]
    assert events[1].event_id > events[2].event_id
    assert events[0].location is None
    assert events[1].location == "Ciudad Real"
    assert events[2].location == "Cordoba"


def test_get_shipment_events_returns_empty_list(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    events = get_shipment_events(db_connection, "SHP-TEST-001")

    assert events == []


def test_get_delivery_constraints_returns_only_requested_shipment_constraints(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_shipment(db_connection, shipment_id="SHP-TEST-002")

    insert_delivery_constraint(db_connection)
    insert_delivery_constraint(
        db_connection,
        shipment_id="SHP-TEST-002",
    )

    constraints = get_delivery_constraints(db_connection, "SHP-TEST-001")

    assert len(constraints) == 1

    constraint = constraints[0]

    assert isinstance(constraint, DeliveryConstraint)
    assert isinstance(constraint.constraint_id, int)
    assert constraint.shipment_id == "SHP-TEST-001"
    assert constraint.window_start_at == PICKUP_AT
    assert constraint.window_end_at == DELIVERY_AT
    assert constraint.requires_appointment is False
    assert constraint.allows_rescheduling is False
    assert constraint.notes is None

    for timestamp in (constraint.created_at, constraint.updated_at):
        assert isinstance(timestamp, datetime)
        assert timestamp.utcoffset() is not None


def test_get_delivery_constraints_returns_ordered_windows(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    original_start = datetime(2027, 1, 10, 13, 0, tzinfo=UTC)
    original_end = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)
    alternative_start = datetime(2027, 1, 11, 8, 0, tzinfo=UTC)
    alternative_end = datetime(2027, 1, 11, 12, 0, tzinfo=UTC)

    insert_delivery_constraint(
        db_connection,
        window_start_at=alternative_start,
        window_end_at=alternative_end,
        requires_appointment=False,
        allows_rescheduling=True,
        notes="Alternative delivery window authorized by the consignee.",
    )
    insert_delivery_constraint(
        db_connection,
        window_start_at=original_start,
        window_end_at=original_end,
        requires_appointment=True,
        allows_rescheduling=False,
        notes="Fixed warehouse appointment.",
    )

    constraints = get_delivery_constraints(db_connection, "SHP-TEST-001")

    assert len(constraints) == 2

    original, alternative = constraints

    assert original.window_start_at == original_start
    assert original.window_end_at == original_end
    assert original.requires_appointment is True
    assert original.allows_rescheduling is False
    assert original.notes == "Fixed warehouse appointment."

    assert alternative.window_start_at == alternative_start
    assert alternative.window_end_at == alternative_end
    assert alternative.requires_appointment is False
    assert alternative.allows_rescheduling is True
    assert alternative.notes == "Alternative delivery window authorized by the consignee."


def test_get_delivery_constraints_returns_empty_list(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    constraints = get_delivery_constraints(db_connection, "SHP-TEST-001")

    assert constraints == []


def test_get_shipment_exceptions_returns_only_requested_shipment_exceptions(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_shipment(db_connection, shipment_id="SHP-TEST-002")

    insert_shipment_exception(db_connection)
    insert_shipment_exception(
        db_connection,
        exception_id="EXC-TEST-002",
        shipment_id="SHP-TEST-002",
    )

    exceptions = get_shipment_exceptions(db_connection, "SHP-TEST-001")

    assert len(exceptions) == 1

    exception = exceptions[0]

    assert isinstance(exception, ShipmentException)
    assert exception.exception_id == "EXC-TEST-001"
    assert exception.shipment_id == "SHP-TEST-001"
    assert exception.exception_type is ShipmentExceptionType.DELIVERY_DELAY
    assert exception.severity is ExceptionSeverity.HIGH
    assert exception.status is ExceptionStatus.OPEN
    assert exception.description == "Estimated delivery exceeds planned delivery"
    assert exception.detected_at == PICKUP_AT
    assert exception.resolved_at is None

    for timestamp in (exception.created_at, exception.updated_at):
        assert isinstance(timestamp, datetime)
        assert timestamp.utcoffset() is not None


def test_get_shipment_exceptions_returns_ordered_exceptions_regardless_of_status(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    shared_detected_at = datetime(2027, 1, 10, 10, 0, tzinfo=UTC)
    latest_detected_at = datetime(2027, 1, 10, 11, 0, tzinfo=UTC)
    resolved_at = datetime(2027, 1, 10, 10, 30, tzinfo=UTC)

    insert_shipment_exception(
        db_connection,
        exception_id="EXC-TEST-001",
        exception_type="MISSING_INFORMATION",
        severity="HIGH",
        status="OPEN",
        detected_at=latest_detected_at,
    )
    insert_shipment_exception(
        db_connection,
        exception_id="EXC-TEST-003",
        exception_type="VEHICLE_BREAKDOWN",
        severity="CRITICAL",
        status="RESOLVED",
        detected_at=shared_detected_at,
        resolved_at=resolved_at,
    )
    insert_shipment_exception(
        db_connection,
        exception_id="EXC-TEST-002",
        exception_type="DELIVERY_DELAY",
        severity="MEDIUM",
        status="IN_PROGRESS",
        detected_at=shared_detected_at,
    )

    exceptions = get_shipment_exceptions(db_connection, "SHP-TEST-001")

    assert len(exceptions) == 3

    assert [exception.exception_id for exception in exceptions] == [
        "EXC-TEST-001",
        "EXC-TEST-003",
        "EXC-TEST-002",
    ]
    assert [exception.detected_at for exception in exceptions] == [
        latest_detected_at,
        shared_detected_at,
        shared_detected_at,
    ]
    assert [exception.status for exception in exceptions] == [
        ExceptionStatus.OPEN,
        ExceptionStatus.RESOLVED,
        ExceptionStatus.IN_PROGRESS,
    ]

    assert exceptions[1].resolved_at == resolved_at
    assert exceptions[1].severity is ExceptionSeverity.CRITICAL


def test_get_shipment_exceptions_returns_empty_list(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    exceptions = get_shipment_exceptions(db_connection, "SHP-TEST-001")

    assert exceptions == []


def test_search_vehicles_returns_ordered_vehicles(
    seeded_connection: psycopg.Connection,
) -> None:
    vehicles = search_vehicles(seeded_connection)

    assert len(vehicles) == 10
    assert all(isinstance(vehicle, Vehicle) for vehicle in vehicles)
    assert [vehicle.vehicle_id for vehicle in vehicles] == [
        f"VEH-{number:03d}" for number in range(1, 11)
    ]


@pytest.mark.parametrize(
    ("filters", "expected_ids"),
    [
        (
            {"status": VehicleStatus.AVAILABLE},
            ["VEH-006", "VEH-007", "VEH-008", "VEH-009"],
        ),
        (
            {"location": "Teruel"},
            ["VEH-002", "VEH-006", "VEH-007", "VEH-008", "VEH-010"],
        ),
        (
            {"min_capacity_kg": Decimal("12000")},
            [
                "VEH-001",
                "VEH-002",
                "VEH-003",
                "VEH-005",
                "VEH-006",
                "VEH-008",
                "VEH-009",
                "VEH-010",
            ],
        ),
        (
            {"is_refrigerated": True},
            ["VEH-002", "VEH-006", "VEH-007", "VEH-009", "VEH-010"],
        ),
        (
            {"is_refrigerated": False},
            ["VEH-001", "VEH-003", "VEH-004", "VEH-005", "VEH-008"],
        ),
    ],
)
def test_search_vehicles_applies_individual_filters(
    seeded_connection: psycopg.Connection,
    filters: dict[str, Any],
    expected_ids: list[str],
) -> None:
    vehicles = search_vehicles(seeded_connection, **filters)

    assert [vehicle.vehicle_id for vehicle in vehicles] == expected_ids


def test_search_vehicles_combines_compatibility_filters(
    seeded_connection: psycopg.Connection,
) -> None:
    vehicles = search_vehicles(
        seeded_connection,
        status=VehicleStatus.AVAILABLE,
        location="Teruel",
        min_capacity_kg=Decimal("8000"),
        is_refrigerated=True,
        unassigned_only=True,
    )

    assert [vehicle.vehicle_id for vehicle in vehicles] == ["VEH-006"]


@pytest.mark.parametrize(
    ("shipment_status", "expected_available"),
    [
        ("PLANNED", False),
        ("IN_TRANSIT", False),
        ("ON_HOLD", False),
        ("DELIVERED", True),
        ("CANCELLED", True),
    ],
)
def test_search_vehicles_excludes_only_active_assignments(
    db_connection: psycopg.Connection,
    shipment_status: str,
    expected_available: bool,
) -> None:
    insert_vehicle(db_connection)
    insert_shipment(
        db_connection,
        vehicle_id="VEH-TEST-001",
        status=shipment_status,
    )

    vehicles = search_vehicles(
        db_connection,
        status=VehicleStatus.AVAILABLE,
        unassigned_only=True,
    )

    expected_ids = ["VEH-TEST-001"] if expected_available else []

    assert [vehicle.vehicle_id for vehicle in vehicles] == expected_ids


def test_search_vehicles_supports_deterministic_pagination(
    seeded_connection: psycopg.Connection,
) -> None:
    first_page = search_vehicles(
        seeded_connection,
        limit=3,
        offset=0,
    )
    second_page = search_vehicles(
        seeded_connection,
        limit=3,
        offset=3,
    )
    last_page = search_vehicles(
        seeded_connection,
        limit=3,
        offset=9,
    )
    empty_page = search_vehicles(
        seeded_connection,
        limit=3,
        offset=12,
    )

    assert [vehicle.vehicle_id for vehicle in first_page] == [
        "VEH-001",
        "VEH-002",
        "VEH-003",
    ]
    assert [vehicle.vehicle_id for vehicle in second_page] == [
        "VEH-004",
        "VEH-005",
        "VEH-006",
    ]
    assert [vehicle.vehicle_id for vehicle in last_page] == ["VEH-010"]
    assert empty_page == []


def test_search_vehicles_paginates_filtered_results(
    seeded_connection: psycopg.Connection,
) -> None:
    vehicles = search_vehicles(
        seeded_connection,
        status=VehicleStatus.AVAILABLE,
        limit=2,
        offset=1,
    )

    assert [vehicle.vehicle_id for vehicle in vehicles] == [
        "VEH-007",
        "VEH-008",
    ]


def test_search_vehicles_returns_empty_list_when_no_vehicle_matches(
    seeded_connection: psycopg.Connection,
) -> None:
    vehicles = search_vehicles(
        seeded_connection,
        status=VehicleStatus.AVAILABLE,
        min_capacity_kg=Decimal("20000"),
    )

    assert vehicles == []


def test_search_vehicles_treats_malicious_location_as_data(
    seeded_connection: psycopg.Connection,
) -> None:
    vehicles = search_vehicles(
        seeded_connection,
        location="' OR '1'='1",
    )

    assert vehicles == []
    assert len(search_vehicles(seeded_connection)) == 10


@pytest.mark.parametrize(
    ("filters", "expected_message"),
    [
        (
            {"limit": 0},
            "Limit must be between",
        ),
        (
            {"limit": MAX_VEHICLE_SEARCH_LIMIT + 1},
            "Limit must be between",
        ),
        (
            {"offset": -1},
            "Offset must be non-negative",
        ),
        (
            {"min_capacity_kg": Decimal("0")},
            "Minimum capacity must be finite and positive",
        ),
        (
            {"min_capacity_kg": Decimal("-100")},
            "Minimum capacity must be finite and positive",
        ),
        (
            {"min_capacity_kg": Decimal("NaN")},
            "Minimum capacity must be finite and positive",
        ),
        (
            {"min_capacity_kg": Decimal("Infinity")},
            "Minimum capacity must be finite and positive",
        ),
    ],
)
def test_search_vehicles_rejects_invalid_parameters(
    db_connection: psycopg.Connection,
    filters: dict[str, Any],
    expected_message: str,
) -> None:
    with pytest.raises(ValueError, match=expected_message):
        search_vehicles(db_connection, **filters)
