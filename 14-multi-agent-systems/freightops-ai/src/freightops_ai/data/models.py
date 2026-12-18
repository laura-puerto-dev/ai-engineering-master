from decimal import Decimal
from enum import StrEnum
from typing import Self

from pydantic import AwareDatetime, BaseModel, Field, model_validator


class VehicleStatus(StrEnum):
    """Operational status of a vehicle."""

    AVAILABLE = "AVAILABLE"
    IN_TRANSIT = "IN_TRANSIT"
    BREAKDOWN = "BREAKDOWN"
    MAINTENANCE = "MAINTENANCE"


class Vehicle(BaseModel):
    """Operational data of a freight vehicle."""

    vehicle_id: str = Field(max_length=20)
    vehicle_type: str
    capacity_kg: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    is_refrigerated: bool
    status: VehicleStatus
    current_location: str | None
    updated_at: AwareDatetime


class ShipmentStatus(StrEnum):
    """Operational status of a shipment."""

    PLANNED = "PLANNED"
    IN_TRANSIT = "IN_TRANSIT"
    ON_HOLD = "ON_HOLD"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class Shipment(BaseModel):
    """Operational data of a freight shipment."""

    shipment_id: str = Field(max_length=20)
    vehicle_id: str | None = Field(max_length=20)
    origin: str
    destination: str
    cargo_description: str
    weight_kg: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    requires_refrigeration: bool
    status: ShipmentStatus
    planned_pickup_at: AwareDatetime
    planned_delivery_at: AwareDatetime
    estimated_delivery_at: AwareDatetime | None
    actual_delivery_at: AwareDatetime | None
    created_at: AwareDatetime
    updated_at: AwareDatetime

    @model_validator(mode="after")
    def validate_delivery_schedule(self) -> Self:
        """Ensure planned delivery occurs after planned pickup."""
        if self.planned_delivery_at <= self.planned_pickup_at:
            raise ValueError("Planned delivery must occur after planned pickup.")

        return self


class ShipmentEventType(StrEnum):
    """Type of operational event associated with a shipment."""

    PICKUP_COMPLETED = "PICKUP_COMPLETED"
    LOCATION_UPDATE = "LOCATION_UPDATE"
    ETA_UPDATE = "ETA_UPDATE"
    DELAY_REPORTED = "DELAY_REPORTED"
    VEHICLE_BREAKDOWN = "VEHICLE_BREAKDOWN"
    VEHICLE_REASSIGNED = "VEHICLE_REASSIGNED"
    DELIVERY_RESCHEDULED = "DELIVERY_RESCHEDULED"
    DELIVERY_COMPLETED = "DELIVERY_COMPLETED"
    MANUAL_UPDATE = "MANUAL_UPDATE"


class ShipmentEvent(BaseModel):
    """Historical operational event associated with a shipment."""

    event_id: int
    shipment_id: str = Field(max_length=20)
    event_type: ShipmentEventType
    event_at: AwareDatetime
    location: str | None
    description: str
    source: str
    created_at: AwareDatetime


class DeliveryConstraint(BaseModel):
    """Authorized delivery window and associated operational constraints."""

    constraint_id: int
    shipment_id: str = Field(max_length=20)
    window_start_at: AwareDatetime
    window_end_at: AwareDatetime
    requires_appointment: bool
    allows_rescheduling: bool
    notes: str | None
    created_at: AwareDatetime
    updated_at: AwareDatetime

    @model_validator(mode="after")
    def validate_delivery_window(self) -> Self:
        """Ensure the delivery window has a positive duration."""
        if self.window_end_at <= self.window_start_at:
            raise ValueError("Delivery window end must occur after its start.")

        return self


class ShipmentExceptionType(StrEnum):
    """Type of operational exception affecting a shipment."""

    DELIVERY_DELAY = "DELIVERY_DELAY"
    VEHICLE_BREAKDOWN = "VEHICLE_BREAKDOWN"
    DELIVERY_WINDOW_CONFLICT = "DELIVERY_WINDOW_CONFLICT"
    MISSING_INFORMATION = "MISSING_INFORMATION"
    CONFLICTING_INFORMATION = "CONFLICTING_INFORMATION"


class ExceptionSeverity(StrEnum):
    """Severity level of a shipment exception."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ExceptionStatus(StrEnum):
    """Resolution status of a shipment exception."""

    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    ESCALATED = "ESCALATED"
    RESOLVED = "RESOLVED"


class ShipmentException(BaseModel):
    """Operational exception associated with a freight shipment."""

    exception_id: str = Field(max_length=20)
    shipment_id: str = Field(max_length=20)
    exception_type: ShipmentExceptionType
    severity: ExceptionSeverity
    status: ExceptionStatus
    description: str
    detected_at: AwareDatetime
    resolved_at: AwareDatetime | None
    created_at: AwareDatetime
    updated_at: AwareDatetime

    @model_validator(mode="after")
    def validate_resolution(self) -> Self:
        """Ensure consistency between resolution status and timestamp."""
        if self.status == ExceptionStatus.RESOLVED:
            if self.resolved_at is None:
                raise ValueError("Resolved exceptions must have a resolution timestamp.")
        elif self.resolved_at is not None:
            raise ValueError("Unresolved exceptions must not have a resolution timestamp.")

        if self.resolved_at is not None and self.resolved_at < self.detected_at:
            raise ValueError("Exception resolution must not occur before detection.")

        return self
