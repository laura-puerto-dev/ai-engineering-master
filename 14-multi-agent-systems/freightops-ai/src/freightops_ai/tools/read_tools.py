import logging
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from decimal import Decimal

import psycopg
from langchain_core.tools import BaseTool, tool
from pydantic import JsonValue, ValidationError

from freightops_ai.data import repository
from freightops_ai.data.database import get_connection
from freightops_ai.data.models import VehicleStatus
from freightops_ai.data.repository import DEFAULT_VEHICLE_SEARCH_LIMIT
from freightops_ai.tools.schemas import (
    ShipmentInput,
    ToolResponse,
    ToolStatus,
    VehicleInput,
    VehicleSearchInput,
)

logger = logging.getLogger(__name__)

type ConnectionProvider = Callable[[], AbstractContextManager[psycopg.Connection]]


@contextmanager
def read_only_connection() -> Generator[psycopg.Connection, None, None]:
    """Provide a connection with a read-only transaction."""
    with get_connection() as conn:
        conn.read_only = True
        yield conn


def _execute_read(
    connection_provider: ConnectionProvider,
    operation: Callable[[psycopg.Connection], ToolResponse],
    *,
    tool_name: str,
) -> ToolResponse:
    """Execute a read operation and handle expected data access errors."""
    try:
        with connection_provider() as conn:
            return operation(conn)

    except (psycopg.Error, ValidationError):
        logger.exception("Read operation failed in tool %s.", tool_name)

        return ToolResponse(
            status=ToolStatus.ERROR,
            message="Unable to retrieve the requested information.",
        )


def create_read_tools(
    connection_provider: ConnectionProvider = read_only_connection,
) -> list[BaseTool]:
    """Create read-only logistics tools using the provided connection provider."""

    @tool(args_schema=ShipmentInput)
    def get_shipment(shipment_id: str) -> dict[str, JsonValue]:
        """Retrieve operational details for a shipment by its unique identifier."""

        def operation(conn: psycopg.Connection) -> ToolResponse:
            shipment = repository.get_shipment(conn, shipment_id)

            if shipment is None:
                return ToolResponse(
                    status=ToolStatus.NOT_FOUND,
                    message=f"Shipment {shipment_id} was not found.",
                )

            return ToolResponse(
                status=ToolStatus.SUCCESS,
                data=shipment.model_dump(mode="json"),
            )

        return _execute_read(
            connection_provider,
            operation,
            tool_name="get_shipment",
        ).model_dump(mode="json")

    @tool(args_schema=VehicleInput)
    def get_vehicle(vehicle_id: str) -> dict[str, JsonValue]:
        """Retrieve operational details for a vehicle by its unique identifier."""

        def operation(conn: psycopg.Connection) -> ToolResponse:
            vehicle = repository.get_vehicle(conn, vehicle_id)

            if vehicle is None:
                return ToolResponse(
                    status=ToolStatus.NOT_FOUND,
                    message=f"Vehicle {vehicle_id} was not found.",
                )

            return ToolResponse(
                status=ToolStatus.SUCCESS,
                data=vehicle.model_dump(mode="json"),
            )

        return _execute_read(
            connection_provider,
            operation,
            tool_name="get_vehicle",
        ).model_dump(mode="json")

    @tool(args_schema=ShipmentInput)
    def get_shipment_events(shipment_id: str) -> dict[str, JsonValue]:
        """Retrieve shipment event history, ordered from newest to oldest."""

        def operation(conn: psycopg.Connection) -> ToolResponse:
            events = repository.get_shipment_events(conn, shipment_id)

            return ToolResponse(
                status=ToolStatus.SUCCESS,
                data=[event.model_dump(mode="json") for event in events],
            )

        return _execute_read(
            connection_provider,
            operation,
            tool_name="get_shipment_events",
        ).model_dump(mode="json")

    @tool(args_schema=ShipmentInput)
    def get_delivery_constraints(shipment_id: str) -> dict[str, JsonValue]:
        """Retrieve authorized delivery windows, appointment and rescheduling constraints."""

        def operation(conn: psycopg.Connection) -> ToolResponse:
            constraints = repository.get_delivery_constraints(conn, shipment_id)

            return ToolResponse(
                status=ToolStatus.SUCCESS,
                data=[constraint.model_dump(mode="json") for constraint in constraints],
            )

        return _execute_read(
            connection_provider,
            operation,
            tool_name="get_delivery_constraints",
        ).model_dump(mode="json")

    @tool(args_schema=ShipmentInput)
    def get_shipment_exceptions(shipment_id: str) -> dict[str, JsonValue]:
        """Retrieve all recorded shipment exceptions, including their severity and status."""

        def operation(conn: psycopg.Connection) -> ToolResponse:
            exceptions = repository.get_shipment_exceptions(conn, shipment_id)

            return ToolResponse(
                status=ToolStatus.SUCCESS,
                data=[exception.model_dump(mode="json") for exception in exceptions],
            )

        return _execute_read(
            connection_provider,
            operation,
            tool_name="get_shipment_exceptions",
        ).model_dump(mode="json")

    @tool(args_schema=VehicleSearchInput)
    def search_vehicles(
        status: VehicleStatus | None = None,
        location: str | None = None,
        min_capacity_kg: Decimal | None = None,
        is_refrigerated: bool | None = None,
        unassigned_only: bool = False,
        limit: int = DEFAULT_VEHICLE_SEARCH_LIMIT,
        offset: int = 0,
    ) -> dict[str, JsonValue]:
        """Search vehicles using optional filters and pagination."""

        def operation(conn: psycopg.Connection) -> ToolResponse:
            vehicles = repository.search_vehicles(
                conn,
                status=status,
                location=location,
                min_capacity_kg=min_capacity_kg,
                is_refrigerated=is_refrigerated,
                unassigned_only=unassigned_only,
                limit=limit,
                offset=offset,
            )

            return ToolResponse(
                status=ToolStatus.SUCCESS,
                data=[vehicle.model_dump(mode="json") for vehicle in vehicles],
            )

        return _execute_read(
            connection_provider,
            operation,
            tool_name="search_vehicles",
        ).model_dump(mode="json")

    return [
        get_shipment,
        get_vehicle,
        get_shipment_events,
        get_delivery_constraints,
        get_shipment_exceptions,
        search_vehicles,
    ]
