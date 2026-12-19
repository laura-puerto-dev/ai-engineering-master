from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from freightops_ai.data.models import VehicleStatus
from freightops_ai.data.repository import (
    DEFAULT_VEHICLE_SEARCH_LIMIT,
    MAX_VEHICLE_SEARCH_LIMIT,
)


class ShipmentInput(BaseModel):
    """Input for shipment-related tools."""

    model_config = ConfigDict(extra="forbid")

    shipment_id: str = Field(
        min_length=1,
        max_length=20,
        description="Unique shipment identifier, for example SHP-1002.",
    )


class VehicleInput(BaseModel):
    """Input for vehicle lookup tools."""

    model_config = ConfigDict(extra="forbid")

    vehicle_id: str = Field(
        min_length=1,
        max_length=20,
        description="Unique vehicle identifier, for example VEH-006.",
    )


class VehicleSearchInput(BaseModel):
    """Input for filtered and paginated vehicle searches."""

    model_config = ConfigDict(extra="forbid")

    status: VehicleStatus | None = Field(
        default=None,
        description="Filter vehicles by their current operational status.",
    )
    location: str | None = Field(
        default=None,
        min_length=1,
        description="Exact current location of the vehicle.",
    )
    min_capacity_kg: Decimal | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="Minimum required vehicle capacity in kilograms, inclusive.",
    )
    is_refrigerated: bool | None = Field(
        default=None,
        description="Filter by refrigeration capability. None disables this filter.",
    )
    unassigned_only: bool = Field(
        default=False,
        description="Exclude vehicles assigned to any active shipment.",
    )
    limit: int = Field(
        default=DEFAULT_VEHICLE_SEARCH_LIMIT,
        ge=1,
        le=MAX_VEHICLE_SEARCH_LIMIT,
        description="Maximum number of vehicles to return.",
    )
    offset: int = Field(
        default=0,
        ge=0,
        description="Number of matching vehicles to skip for pagination.",
    )


class ToolStatus(StrEnum):
    """Possible outcomes of a tool invocation."""

    SUCCESS = "success"
    NOT_FOUND = "not_found"
    ERROR = "error"


class ToolResponse(BaseModel):
    """Common response contract for agent tools."""

    model_config = ConfigDict(extra="forbid")

    status: ToolStatus
    data: dict[str, JsonValue] | list[dict[str, JsonValue]] | None = None
    message: str | None = None

    @model_validator(mode="after")
    def validate_response(self) -> "ToolResponse":
        if self.status == ToolStatus.SUCCESS:
            if self.data is None:
                raise ValueError("Successful responses must contain data.")
        else:
            if self.data is not None:
                raise ValueError("Unsuccessful responses must not contain data.")
            if not self.message or not self.message.strip():
                raise ValueError("Unsuccessful responses must contain a message.")

        return self
