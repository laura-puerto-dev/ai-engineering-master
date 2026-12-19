from contextlib import nullcontext

import psycopg
import pytest
from langchain_core.tools import BaseTool
from pydantic import ValidationError

from freightops_ai.data.seed import seed_database
from freightops_ai.tools.read_tools import (
    create_read_tools,
    read_only_connection,
)

pytestmark = pytest.mark.integration


@pytest.fixture
def read_tools(
    db_connection: psycopg.Connection,
) -> dict[str, BaseTool]:
    """Create read tools using the isolated test database connection."""
    seed_database(db_connection)

    tools = create_read_tools(
        connection_provider=lambda: nullcontext(db_connection),
    )

    return {tool.name: tool for tool in tools}


def test_read_only_connection_rejects_writes(
    db_connection: psycopg.Connection,
) -> None:
    with (
        pytest.raises(psycopg.errors.ReadOnlySqlTransaction),
        read_only_connection() as conn,
        conn.cursor() as cur,
    ):
        cur.execute("SHOW transaction_read_only")

        assert cur.fetchone() == ("on",)

        cur.execute(
            """
                UPDATE vehicles
                SET status = 'MAINTENANCE'
                WHERE FALSE
                """
        )

    assert conn.closed


def test_get_shipment_tool_returns_serialized_shipment(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_shipment"].invoke({"shipment_id": "SHP-1002"})

    assert result["status"] == "success"
    assert result["message"] is None

    data = result["data"]

    assert data["shipment_id"] == "SHP-1002"
    assert data["vehicle_id"] == "VEH-002"
    assert data["status"] == "ON_HOLD"
    assert data["weight_kg"] == "8000.00"
    assert data["requires_refrigeration"] is True
    assert data["estimated_delivery_at"] is None


def test_get_shipment_tool_returns_not_found(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_shipment"].invoke({"shipment_id": "SHP-9999"})

    assert result == {
        "status": "not_found",
        "data": None,
        "message": "Shipment SHP-9999 was not found.",
    }


def test_get_shipment_tool_rejects_invalid_input(
    read_tools: dict[str, BaseTool],
) -> None:
    with pytest.raises(ValidationError):
        read_tools["get_shipment"].invoke({"shipment_id": ""})


def test_get_vehicle_tool_returns_serialized_vehicle(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_vehicle"].invoke({"vehicle_id": "VEH-002"})

    assert result["status"] == "success"
    assert result["message"] is None

    data = result["data"]

    assert data["vehicle_id"] == "VEH-002"
    assert data["status"] == "BREAKDOWN"
    assert data["capacity_kg"] == "12000.00"
    assert data["is_refrigerated"] is True
    assert data["current_location"] == "Teruel"


def test_get_vehicle_tool_returns_not_found(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_vehicle"].invoke({"vehicle_id": "VEH-999"})

    assert result == {
        "status": "not_found",
        "data": None,
        "message": "Vehicle VEH-999 was not found.",
    }


def test_get_shipment_events_tool_returns_serialized_events(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_shipment_events"].invoke({"shipment_id": "SHP-1002"})

    assert result["status"] == "success"
    assert result["message"] is None

    events = result["data"]

    assert len(events) == 4
    assert events[0]["event_type"] == "MANUAL_UPDATE"
    assert isinstance(events[0]["event_at"], str)
    assert any(event["event_type"] == "VEHICLE_BREAKDOWN" for event in events)


def test_get_delivery_constraints_tool_returns_serialized_constraints(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_delivery_constraints"].invoke({"shipment_id": "SHP-1001"})

    assert result["status"] == "success"
    assert result["message"] is None

    constraints = result["data"]

    assert len(constraints) == 2
    assert all(constraint["allows_rescheduling"] for constraint in constraints)
    assert isinstance(constraints[0]["window_start_at"], str)


def test_get_shipment_exceptions_tool_returns_serialized_exceptions(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_shipment_exceptions"].invoke({"shipment_id": "SHP-1004"})

    assert result["status"] == "success"
    assert result["message"] is None

    exceptions = result["data"]

    assert len(exceptions) == 2
    assert {exception["exception_type"] for exception in exceptions} == {
        "CONFLICTING_INFORMATION",
        "MISSING_INFORMATION",
    }


def test_get_shipment_exceptions_tool_returns_empty_collection(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["get_shipment_exceptions"].invoke({"shipment_id": "SHP-1005"})

    assert result == {
        "status": "success",
        "data": [],
        "message": None,
    }


def test_search_vehicles_tool_accepts_combined_filters(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["search_vehicles"].invoke(
        {
            "status": "AVAILABLE",
            "location": "Teruel",
            "min_capacity_kg": "8000",
            "is_refrigerated": True,
            "unassigned_only": True,
        }
    )

    assert result["status"] == "success"
    assert result["message"] is None

    vehicles = result["data"]

    assert len(vehicles) == 1
    assert vehicles[0]["vehicle_id"] == "VEH-006"
    assert vehicles[0]["capacity_kg"] == "12000.00"
    assert vehicles[0]["is_refrigerated"] is True


def test_search_vehicles_tool_supports_pagination(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["search_vehicles"].invoke({"limit": 2, "offset": 1})

    assert result["status"] == "success"
    assert [vehicle["vehicle_id"] for vehicle in result["data"]] == ["VEH-002", "VEH-003"]


def test_search_vehicles_tool_accepts_empty_arguments(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["search_vehicles"].invoke({})

    assert result["status"] == "success"
    assert len(result["data"]) == 10


def test_search_vehicles_tool_returns_empty_collection(
    read_tools: dict[str, BaseTool],
) -> None:
    result = read_tools["search_vehicles"].invoke({"location": "London"})

    assert result == {
        "status": "success",
        "data": [],
        "message": None,
    }


def test_search_vehicles_tool_rejects_invalid_filters(
    read_tools: dict[str, BaseTool],
) -> None:
    with pytest.raises(ValidationError):
        read_tools["search_vehicles"].invoke({"limit": 101})
