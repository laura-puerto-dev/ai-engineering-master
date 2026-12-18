from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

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


@pytest.fixture
def vehicle_data() -> dict[str, Any]:
    """Provide valid vehicle data for model validation tests."""
    return {
        "vehicle_id": "VEH-TEST-001",
        "vehicle_type": "TRUCK",
        "capacity_kg": Decimal("12000.00"),
        "is_refrigerated": True,
        "status": "AVAILABLE",
        "current_location": "Teruel",
        "updated_at": datetime(2027, 1, 10, 8, 0, tzinfo=UTC),
    }


def test_vehicle_accepts_valid_data(
    vehicle_data: dict[str, Any],
) -> None:
    vehicle = Vehicle.model_validate(vehicle_data)

    assert vehicle.vehicle_id == "VEH-TEST-001"
    assert vehicle.vehicle_type == "TRUCK"
    assert vehicle.capacity_kg == Decimal("12000.00")
    assert vehicle.is_refrigerated is True
    assert vehicle.status is VehicleStatus.AVAILABLE
    assert vehicle.current_location == "Teruel"
    assert vehicle.updated_at == vehicle_data["updated_at"]


@pytest.mark.parametrize("status", list(VehicleStatus))
def test_vehicle_accepts_valid_statuses(
    vehicle_data: dict[str, Any],
    status: VehicleStatus,
) -> None:
    vehicle_data["status"] = status.value

    vehicle = Vehicle.model_validate(vehicle_data)

    assert vehicle.status is status


def test_vehicle_accepts_unknown_location(
    vehicle_data: dict[str, Any],
) -> None:
    vehicle_data["current_location"] = None

    vehicle = Vehicle.model_validate(vehicle_data)

    assert vehicle.current_location is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("vehicle_id", "V" * 21),
        ("capacity_kg", Decimal("0")),
        ("capacity_kg", Decimal("-100")),
        ("capacity_kg", Decimal("100.001")),
        ("capacity_kg", Decimal("100000000.00")),
        ("status", "UNKNOWN"),
        ("updated_at", datetime(2027, 1, 10, 8, 0)),
    ],
)
def test_vehicle_rejects_invalid_data(
    vehicle_data: dict[str, Any],
    field: str,
    value: Any,
) -> None:
    vehicle_data[field] = value

    with pytest.raises(ValidationError) as exc_info:
        Vehicle.model_validate(vehicle_data)

    assert exc_info.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize(
    "field",
    [
        "vehicle_id",
        "vehicle_type",
        "capacity_kg",
        "is_refrigerated",
        "status",
        "current_location",
        "updated_at",
    ],
)
def test_vehicle_requires_all_fields(
    vehicle_data: dict[str, Any],
    field: str,
) -> None:
    del vehicle_data[field]

    with pytest.raises(ValidationError) as exc_info:
        Vehicle.model_validate(vehicle_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == (field,)
    assert error["type"] == "missing"


@pytest.fixture
def shipment_data() -> dict[str, Any]:
    """Provide valid shipment data for model validation tests."""
    return {
        "shipment_id": "SHP-TEST-001",
        "vehicle_id": "VEH-TEST-001",
        "origin": "Teruel",
        "destination": "Madrid",
        "cargo_description": "Industrial components",
        "weight_kg": Decimal("5000.00"),
        "requires_refrigeration": False,
        "status": "IN_TRANSIT",
        "planned_pickup_at": datetime(2027, 1, 10, 8, 0, tzinfo=UTC),
        "planned_delivery_at": datetime(2027, 1, 10, 18, 0, tzinfo=UTC),
        "estimated_delivery_at": datetime(2027, 1, 10, 17, 0, tzinfo=UTC),
        "actual_delivery_at": None,
        "created_at": datetime(2027, 1, 9, 8, 0, tzinfo=UTC),
        "updated_at": datetime(2027, 1, 10, 12, 0, tzinfo=UTC),
    }


def test_shipment_accepts_valid_data(
    shipment_data: dict[str, Any],
) -> None:
    shipment = Shipment.model_validate(shipment_data)

    assert shipment.shipment_id == "SHP-TEST-001"
    assert shipment.vehicle_id == "VEH-TEST-001"
    assert shipment.origin == "Teruel"
    assert shipment.destination == "Madrid"
    assert shipment.cargo_description == "Industrial components"
    assert shipment.weight_kg == Decimal("5000.00")
    assert shipment.requires_refrigeration is False
    assert shipment.status is ShipmentStatus.IN_TRANSIT
    assert shipment.planned_pickup_at == shipment_data["planned_pickup_at"]
    assert shipment.planned_delivery_at == shipment_data["planned_delivery_at"]
    assert shipment.estimated_delivery_at == shipment_data["estimated_delivery_at"]
    assert shipment.actual_delivery_at is None
    assert shipment.created_at == shipment_data["created_at"]
    assert shipment.updated_at == shipment_data["updated_at"]


@pytest.mark.parametrize("status", list(ShipmentStatus))
def test_shipment_accepts_valid_statuses(
    shipment_data: dict[str, Any],
    status: ShipmentStatus,
) -> None:
    shipment_data["status"] = status.value

    shipment = Shipment.model_validate(shipment_data)

    assert shipment.status is status


@pytest.mark.parametrize(
    "field",
    [
        "vehicle_id",
        "estimated_delivery_at",
        "actual_delivery_at",
    ],
)
def test_shipment_accepts_nullable_fields(
    shipment_data: dict[str, Any],
    field: str,
) -> None:
    shipment_data[field] = None

    shipment = Shipment.model_validate(shipment_data)

    assert getattr(shipment, field) is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("shipment_id", "S" * 21),
        ("vehicle_id", "V" * 21),
        ("weight_kg", Decimal("0")),
        ("weight_kg", Decimal("-100")),
        ("weight_kg", Decimal("100.001")),
        ("weight_kg", Decimal("100000000.00")),
        ("status", "UNKNOWN"),
        ("status", "DELAYED"),
        ("planned_pickup_at", datetime(2027, 1, 10, 8, 0)),
        ("planned_delivery_at", datetime(2027, 1, 10, 18, 0)),
        ("estimated_delivery_at", datetime(2027, 1, 10, 17, 0)),
        ("actual_delivery_at", datetime(2027, 1, 10, 17, 0)),
        ("created_at", datetime(2027, 1, 9, 8, 0)),
        ("updated_at", datetime(2027, 1, 10, 12, 0)),
    ],
)
def test_shipment_rejects_invalid_data(
    shipment_data: dict[str, Any],
    field: str,
    value: Any,
) -> None:
    shipment_data[field] = value

    with pytest.raises(ValidationError) as exc_info:
        Shipment.model_validate(shipment_data)

    assert exc_info.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize(
    "field",
    [
        "shipment_id",
        "vehicle_id",
        "origin",
        "destination",
        "cargo_description",
        "weight_kg",
        "requires_refrigeration",
        "status",
        "planned_pickup_at",
        "planned_delivery_at",
        "estimated_delivery_at",
        "actual_delivery_at",
        "created_at",
        "updated_at",
    ],
)
def test_shipment_requires_all_fields(
    shipment_data: dict[str, Any],
    field: str,
) -> None:
    del shipment_data[field]

    with pytest.raises(ValidationError) as exc_info:
        Shipment.model_validate(shipment_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == (field,)
    assert error["type"] == "missing"


@pytest.mark.parametrize(
    "planned_delivery_at",
    [
        datetime(2027, 1, 10, 8, 0, tzinfo=UTC),
        datetime(2027, 1, 10, 7, 0, tzinfo=UTC),
    ],
)
def test_shipment_rejects_invalid_delivery_schedule(
    shipment_data: dict[str, Any],
    planned_delivery_at: datetime,
) -> None:
    shipment_data["planned_delivery_at"] = planned_delivery_at

    with pytest.raises(ValidationError) as exc_info:
        Shipment.model_validate(shipment_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == ()
    assert error["type"] == "value_error"
    assert "Planned delivery must occur after planned pickup." in error["msg"]


def test_shipment_accepts_delayed_delivery(
    shipment_data: dict[str, Any],
) -> None:
    shipment_data["estimated_delivery_at"] = datetime(2027, 1, 10, 21, 0, tzinfo=UTC)

    shipment = Shipment.model_validate(shipment_data)

    assert shipment.estimated_delivery_at is not None
    assert shipment.estimated_delivery_at > shipment.planned_delivery_at
    assert shipment.status is ShipmentStatus.IN_TRANSIT


def test_shipment_accepts_unknown_estimated_delivery(
    shipment_data: dict[str, Any],
) -> None:
    shipment_data["status"] = "ON_HOLD"
    shipment_data["estimated_delivery_at"] = None

    shipment = Shipment.model_validate(shipment_data)

    assert shipment.status is ShipmentStatus.ON_HOLD
    assert shipment.estimated_delivery_at is None


def test_shipment_accepts_late_actual_delivery(
    shipment_data: dict[str, Any],
) -> None:
    shipment_data["status"] = "DELIVERED"
    shipment_data["actual_delivery_at"] = datetime(2027, 1, 10, 22, 0, tzinfo=UTC)

    shipment = Shipment.model_validate(shipment_data)

    assert shipment.actual_delivery_at is not None
    assert shipment.actual_delivery_at > shipment.planned_delivery_at
    assert shipment.status is ShipmentStatus.DELIVERED


@pytest.fixture
def shipment_event_data() -> dict[str, Any]:
    """Provide valid shipment event data for model validation tests."""
    return {
        "event_id": 1,
        "shipment_id": "SHP-TEST-001",
        "event_type": "LOCATION_UPDATE",
        "event_at": datetime(2027, 1, 10, 10, 0, tzinfo=UTC),
        "location": "Teruel",
        "description": "Vehicle location confirmed",
        "source": "GPS",
        "created_at": datetime(2027, 1, 10, 10, 0, tzinfo=UTC),
    }


def test_shipment_event_accepts_valid_data(
    shipment_event_data: dict[str, Any],
) -> None:
    event = ShipmentEvent.model_validate(shipment_event_data)

    assert event.event_id == 1
    assert event.shipment_id == "SHP-TEST-001"
    assert event.event_type is ShipmentEventType.LOCATION_UPDATE
    assert event.event_at == shipment_event_data["event_at"]
    assert event.location == "Teruel"
    assert event.description == "Vehicle location confirmed"
    assert event.source == "GPS"
    assert event.created_at == shipment_event_data["created_at"]


@pytest.mark.parametrize("event_type", list(ShipmentEventType))
def test_shipment_event_accepts_valid_event_types(
    shipment_event_data: dict[str, Any],
    event_type: ShipmentEventType,
) -> None:
    shipment_event_data["event_type"] = event_type.value

    event = ShipmentEvent.model_validate(shipment_event_data)

    assert event.event_type is event_type


def test_shipment_event_accepts_unknown_location(
    shipment_event_data: dict[str, Any],
) -> None:
    shipment_event_data["location"] = None

    event = ShipmentEvent.model_validate(shipment_event_data)

    assert event.location is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("event_id", "INVALID"),
        ("shipment_id", "S" * 21),
        ("event_type", "UNKNOWN"),
        ("event_at", datetime(2027, 1, 10, 10, 0)),
        ("created_at", datetime(2027, 1, 10, 10, 0)),
        ("description", None),
        ("source", None),
    ],
)
def test_shipment_event_rejects_invalid_data(
    shipment_event_data: dict[str, Any],
    field: str,
    value: Any,
) -> None:
    shipment_event_data[field] = value

    with pytest.raises(ValidationError) as exc_info:
        ShipmentEvent.model_validate(shipment_event_data)

    assert exc_info.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize(
    "field",
    [
        "event_id",
        "shipment_id",
        "event_type",
        "event_at",
        "location",
        "description",
        "source",
        "created_at",
    ],
)
def test_shipment_event_requires_all_fields(
    shipment_event_data: dict[str, Any],
    field: str,
) -> None:
    del shipment_event_data[field]

    with pytest.raises(ValidationError) as exc_info:
        ShipmentEvent.model_validate(shipment_event_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == (field,)
    assert error["type"] == "missing"


@pytest.mark.parametrize(
    "source",
    [
        "TMS",
        "GPS",
        "DRIVER",
        "OPERATOR",
        "IOT_SENSOR",
        "EXTERNAL_CARRIER_API",
    ],
)
def test_shipment_event_accepts_extensible_sources(
    shipment_event_data: dict[str, Any],
    source: str,
) -> None:
    shipment_event_data["source"] = source

    event = ShipmentEvent.model_validate(shipment_event_data)

    assert event.source == source


def test_shipment_event_accepts_delayed_registration(
    shipment_event_data: dict[str, Any],
) -> None:
    shipment_event_data["created_at"] = datetime(2027, 1, 10, 10, 15, tzinfo=UTC)

    event = ShipmentEvent.model_validate(shipment_event_data)

    assert event.created_at > event.event_at


def test_shipment_event_preserves_timestamp_discrepancies(
    shipment_event_data: dict[str, Any],
) -> None:
    shipment_event_data["created_at"] = datetime(2027, 1, 10, 9, 55, tzinfo=UTC)

    event = ShipmentEvent.model_validate(shipment_event_data)

    assert event.created_at < event.event_at


@pytest.fixture
def delivery_constraint_data() -> dict[str, Any]:
    """Provide valid delivery constraint data for model validation tests."""
    return {
        "constraint_id": 1,
        "shipment_id": "SHP-TEST-001",
        "window_start_at": datetime(2027, 1, 10, 14, 0, tzinfo=UTC),
        "window_end_at": datetime(2027, 1, 10, 18, 0, tzinfo=UTC),
        "requires_appointment": False,
        "allows_rescheduling": True,
        "notes": "Alternative delivery window authorized by the consignee.",
        "created_at": datetime(2027, 1, 9, 8, 0, tzinfo=UTC),
        "updated_at": datetime(2027, 1, 9, 8, 0, tzinfo=UTC),
    }


def test_delivery_constraint_accepts_valid_data(
    delivery_constraint_data: dict[str, Any],
) -> None:
    constraint = DeliveryConstraint.model_validate(delivery_constraint_data)

    assert constraint.constraint_id == 1
    assert constraint.shipment_id == "SHP-TEST-001"
    assert constraint.window_start_at == delivery_constraint_data["window_start_at"]
    assert constraint.window_end_at == delivery_constraint_data["window_end_at"]
    assert constraint.requires_appointment is False
    assert constraint.allows_rescheduling is True
    assert constraint.notes == delivery_constraint_data["notes"]
    assert constraint.created_at == delivery_constraint_data["created_at"]
    assert constraint.updated_at == delivery_constraint_data["updated_at"]


@pytest.mark.parametrize(
    ("requires_appointment", "allows_rescheduling"),
    [
        (False, False),
        (False, True),
        (True, False),
        (True, True),
    ],
)
def test_delivery_constraint_accepts_independent_flags(
    delivery_constraint_data: dict[str, Any],
    requires_appointment: bool,
    allows_rescheduling: bool,
) -> None:
    delivery_constraint_data["requires_appointment"] = requires_appointment
    delivery_constraint_data["allows_rescheduling"] = allows_rescheduling

    constraint = DeliveryConstraint.model_validate(delivery_constraint_data)

    assert constraint.requires_appointment is requires_appointment
    assert constraint.allows_rescheduling is allows_rescheduling


def test_delivery_constraint_accepts_null_notes(
    delivery_constraint_data: dict[str, Any],
) -> None:
    delivery_constraint_data["notes"] = None

    constraint = DeliveryConstraint.model_validate(delivery_constraint_data)

    assert constraint.notes is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("constraint_id", "INVALID"),
        ("shipment_id", "S" * 21),
        ("window_start_at", datetime(2027, 1, 10, 14, 0)),
        ("window_end_at", datetime(2027, 1, 10, 18, 0)),
        ("created_at", datetime(2027, 1, 9, 8, 0)),
        ("updated_at", datetime(2027, 1, 9, 8, 0)),
        ("requires_appointment", None),
        ("allows_rescheduling", None),
    ],
)
def test_delivery_constraint_rejects_invalid_data(
    delivery_constraint_data: dict[str, Any],
    field: str,
    value: Any,
) -> None:
    delivery_constraint_data[field] = value

    with pytest.raises(ValidationError) as exc_info:
        DeliveryConstraint.model_validate(delivery_constraint_data)

    assert exc_info.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize(
    "field",
    [
        "constraint_id",
        "shipment_id",
        "window_start_at",
        "window_end_at",
        "requires_appointment",
        "allows_rescheduling",
        "notes",
        "created_at",
        "updated_at",
    ],
)
def test_delivery_constraint_requires_all_fields(
    delivery_constraint_data: dict[str, Any],
    field: str,
) -> None:
    del delivery_constraint_data[field]

    with pytest.raises(ValidationError) as exc_info:
        DeliveryConstraint.model_validate(delivery_constraint_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == (field,)
    assert error["type"] == "missing"


@pytest.mark.parametrize(
    "window_end_at",
    [
        datetime(2027, 1, 10, 14, 0, tzinfo=UTC),
        datetime(2027, 1, 10, 13, 0, tzinfo=UTC),
    ],
)
def test_delivery_constraint_rejects_invalid_window(
    delivery_constraint_data: dict[str, Any],
    window_end_at: datetime,
) -> None:
    delivery_constraint_data["window_end_at"] = window_end_at

    with pytest.raises(ValidationError) as exc_info:
        DeliveryConstraint.model_validate(delivery_constraint_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == ()
    assert error["type"] == "value_error"
    assert "Delivery window end must occur after its start." in error["msg"]


def test_delivery_constraint_accepts_multi_day_window(
    delivery_constraint_data: dict[str, Any],
) -> None:
    delivery_constraint_data["window_start_at"] = datetime(2027, 1, 10, 22, 0, tzinfo=UTC)
    delivery_constraint_data["window_end_at"] = datetime(2027, 1, 11, 6, 0, tzinfo=UTC)

    constraint = DeliveryConstraint.model_validate(delivery_constraint_data)

    assert constraint.window_start_at.date() < constraint.window_end_at.date()
    assert constraint.window_end_at > constraint.window_start_at


@pytest.fixture
def shipment_exception_data() -> dict[str, Any]:
    """Provide valid shipment exception data for model validation tests."""
    return {
        "exception_id": "EXC-TEST-001",
        "shipment_id": "SHP-TEST-001",
        "exception_type": "DELIVERY_DELAY",
        "severity": "HIGH",
        "status": "OPEN",
        "description": "Estimated delivery exceeds planned delivery",
        "detected_at": datetime(2027, 1, 10, 10, 0, tzinfo=UTC),
        "resolved_at": None,
        "created_at": datetime(2027, 1, 10, 10, 0, tzinfo=UTC),
        "updated_at": datetime(2027, 1, 10, 10, 0, tzinfo=UTC),
    }


def test_shipment_exception_accepts_valid_data(
    shipment_exception_data: dict[str, Any],
) -> None:
    exception = ShipmentException.model_validate(shipment_exception_data)

    assert exception.exception_id == "EXC-TEST-001"
    assert exception.shipment_id == "SHP-TEST-001"
    assert exception.exception_type is ShipmentExceptionType.DELIVERY_DELAY
    assert exception.severity is ExceptionSeverity.HIGH
    assert exception.status is ExceptionStatus.OPEN
    assert exception.description == "Estimated delivery exceeds planned delivery"
    assert exception.detected_at == shipment_exception_data["detected_at"]
    assert exception.resolved_at is None
    assert exception.created_at == shipment_exception_data["created_at"]
    assert exception.updated_at == shipment_exception_data["updated_at"]


@pytest.mark.parametrize("exception_type", list(ShipmentExceptionType))
def test_shipment_exception_accepts_valid_types(
    shipment_exception_data: dict[str, Any],
    exception_type: ShipmentExceptionType,
) -> None:
    shipment_exception_data["exception_type"] = exception_type.value

    exception = ShipmentException.model_validate(shipment_exception_data)

    assert exception.exception_type is exception_type


@pytest.mark.parametrize("severity", list(ExceptionSeverity))
def test_shipment_exception_accepts_valid_severities(
    shipment_exception_data: dict[str, Any],
    severity: ExceptionSeverity,
) -> None:
    shipment_exception_data["severity"] = severity.value

    exception = ShipmentException.model_validate(shipment_exception_data)

    assert exception.severity is severity


@pytest.mark.parametrize("status", list(ExceptionStatus))
def test_shipment_exception_accepts_valid_statuses(
    shipment_exception_data: dict[str, Any],
    status: ExceptionStatus,
) -> None:
    shipment_exception_data["status"] = status.value

    if status is ExceptionStatus.RESOLVED:
        shipment_exception_data["resolved_at"] = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)

    exception = ShipmentException.model_validate(shipment_exception_data)

    assert exception.status is status
    assert exception.resolved_at == shipment_exception_data["resolved_at"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("exception_id", "E" * 21),
        ("shipment_id", "S" * 21),
        ("exception_type", "UNKNOWN"),
        ("severity", "UNKNOWN"),
        ("status", "UNKNOWN"),
        ("description", None),
        ("detected_at", datetime(2027, 1, 10, 10, 0)),
        ("resolved_at", datetime(2027, 1, 10, 12, 0)),
        ("created_at", datetime(2027, 1, 10, 10, 0)),
        ("updated_at", datetime(2027, 1, 10, 10, 0)),
    ],
)
def test_shipment_exception_rejects_invalid_data(
    shipment_exception_data: dict[str, Any],
    field: str,
    value: Any,
) -> None:
    shipment_exception_data[field] = value

    with pytest.raises(ValidationError) as exc_info:
        ShipmentException.model_validate(shipment_exception_data)

    assert exc_info.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize(
    "field",
    [
        "exception_id",
        "shipment_id",
        "exception_type",
        "severity",
        "status",
        "description",
        "detected_at",
        "resolved_at",
        "created_at",
        "updated_at",
    ],
)
def test_shipment_exception_requires_all_fields(
    shipment_exception_data: dict[str, Any],
    field: str,
) -> None:
    del shipment_exception_data[field]

    with pytest.raises(ValidationError) as exc_info:
        ShipmentException.model_validate(shipment_exception_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == (field,)
    assert error["type"] == "missing"


def test_shipment_exception_rejects_resolved_without_timestamp(
    shipment_exception_data: dict[str, Any],
) -> None:
    shipment_exception_data["status"] = "RESOLVED"

    with pytest.raises(ValidationError) as exc_info:
        ShipmentException.model_validate(shipment_exception_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == ()
    assert error["type"] == "value_error"
    assert "Resolved exceptions must have a resolution timestamp." in error["msg"]


@pytest.mark.parametrize(
    "status",
    [
        ExceptionStatus.OPEN,
        ExceptionStatus.IN_PROGRESS,
        ExceptionStatus.ESCALATED,
    ],
)
def test_shipment_exception_rejects_unresolved_with_timestamp(
    shipment_exception_data: dict[str, Any],
    status: ExceptionStatus,
) -> None:
    shipment_exception_data["status"] = status.value
    shipment_exception_data["resolved_at"] = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)

    with pytest.raises(ValidationError) as exc_info:
        ShipmentException.model_validate(shipment_exception_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == ()
    assert error["type"] == "value_error"
    assert "Unresolved exceptions must not have a resolution timestamp." in error["msg"]


def test_shipment_exception_rejects_resolution_before_detection(
    shipment_exception_data: dict[str, Any],
) -> None:
    shipment_exception_data["status"] = "RESOLVED"
    shipment_exception_data["resolved_at"] = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)

    with pytest.raises(ValidationError) as exc_info:
        ShipmentException.model_validate(shipment_exception_data)

    error = exc_info.value.errors()[0]

    assert error["loc"] == ()
    assert error["type"] == "value_error"
    assert "Exception resolution must not occur before detection." in error["msg"]


@pytest.mark.parametrize(
    "resolved_at",
    [
        datetime(2027, 1, 10, 10, 0, tzinfo=UTC),
        datetime(2027, 1, 10, 12, 0, tzinfo=UTC),
    ],
)
def test_shipment_exception_accepts_valid_resolution_timestamp(
    shipment_exception_data: dict[str, Any],
    resolved_at: datetime,
) -> None:
    shipment_exception_data["status"] = "RESOLVED"
    shipment_exception_data["resolved_at"] = resolved_at

    exception = ShipmentException.model_validate(shipment_exception_data)

    assert exception.status is ExceptionStatus.RESOLVED
    assert exception.resolved_at is not None
    assert exception.resolved_at == resolved_at
    assert exception.resolved_at >= exception.detected_at


@pytest.mark.parametrize(
    ("severity", "status", "resolved_at"),
    [
        (
            ExceptionSeverity.CRITICAL,
            ExceptionStatus.RESOLVED,
            datetime(2027, 1, 10, 12, 0, tzinfo=UTC),
        ),
        (
            ExceptionSeverity.LOW,
            ExceptionStatus.OPEN,
            None,
        ),
    ],
)
def test_shipment_exception_accepts_independent_severity_and_status(
    shipment_exception_data: dict[str, Any],
    severity: ExceptionSeverity,
    status: ExceptionStatus,
    resolved_at: datetime | None,
) -> None:
    shipment_exception_data["severity"] = severity.value
    shipment_exception_data["status"] = status.value
    shipment_exception_data["resolved_at"] = resolved_at

    exception = ShipmentException.model_validate(shipment_exception_data)

    assert exception.severity is severity
    assert exception.status is status
    assert exception.resolved_at == resolved_at
