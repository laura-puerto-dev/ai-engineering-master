import logging
from contextlib import nullcontext
from decimal import Decimal
from typing import Any
from unittest.mock import Mock

import psycopg
import pytest
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import BaseModel, ValidationError

from freightops_ai.data.models import VehicleStatus
from freightops_ai.data.repository import (
    DEFAULT_VEHICLE_SEARCH_LIMIT,
    MAX_VEHICLE_SEARCH_LIMIT,
)
from freightops_ai.tools.read_tools import _execute_read, create_read_tools
from freightops_ai.tools.schemas import (
    ShipmentInput,
    ToolResponse,
    ToolStatus,
    VehicleInput,
    VehicleSearchInput,
)


def test_lookup_inputs_accept_valid_identifiers() -> None:
    shipment = ShipmentInput(shipment_id="SHP-1002")
    vehicle = VehicleInput(vehicle_id="VEH-006")

    assert shipment.shipment_id == "SHP-1002"
    assert vehicle.vehicle_id == "VEH-006"


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (ShipmentInput, {}),
        (VehicleInput, {"vehicle_id": ""}),
        (ShipmentInput, {"shipment_id": "S" * 21}),
        (ShipmentInput, {"shipment_id": "SHP-1002", "unknown": True}),
        (VehicleSearchInput, {"destination": "Madrid"}),
    ],
)
def test_tool_inputs_reject_invalid_arguments(
    model: type[ShipmentInput | VehicleInput | VehicleSearchInput],
    payload: dict[str, Any],
) -> None:
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_vehicle_search_input_defaults() -> None:
    search = VehicleSearchInput()

    assert search.status is None
    assert search.location is None
    assert search.min_capacity_kg is None
    assert search.is_refrigerated is None
    assert search.unassigned_only is False
    assert search.limit == DEFAULT_VEHICLE_SEARCH_LIMIT
    assert search.offset == 0


def test_vehicle_search_input_parses_filters() -> None:
    search = VehicleSearchInput.model_validate(
        {
            "status": "AVAILABLE",
            "location": "Teruel",
            "min_capacity_kg": "8000.00",
            "is_refrigerated": False,
            "unassigned_only": True,
            "limit": 10,
            "offset": 5,
        }
    )

    assert search.status == VehicleStatus.AVAILABLE
    assert search.location == "Teruel"
    assert search.min_capacity_kg == Decimal("8000.00")
    assert search.is_refrigerated is False
    assert search.unassigned_only is True
    assert search.limit == 10
    assert search.offset == 5


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "UNKNOWN"},
        {"min_capacity_kg": 0},
        {"min_capacity_kg": "NaN"},
        {"limit": 0},
        {"limit": MAX_VEHICLE_SEARCH_LIMIT + 1},
        {"offset": -1},
    ],
)
def test_vehicle_search_input_rejects_invalid_filters(
    payload: dict[str, Any],
) -> None:
    with pytest.raises(ValidationError):
        VehicleSearchInput.model_validate(payload)


@pytest.mark.parametrize(
    "data",
    [
        {"shipment_id": "SHP-1002", "weight_kg": "8000.00"},
        [{"vehicle_id": "VEH-006"}],
        [],
    ],
)
def test_successful_tool_response_serialization(
    data: Any,
) -> None:
    response = ToolResponse(
        status=ToolStatus.SUCCESS,
        data=data,
    )

    assert response.model_dump(mode="json") == {
        "status": "success",
        "data": data,
        "message": None,
    }


@pytest.mark.parametrize(
    "status",
    [ToolStatus.NOT_FOUND, ToolStatus.ERROR],
)
def test_unsuccessful_tool_response_serialization(
    status: ToolStatus,
) -> None:
    response = ToolResponse(
        status=status,
        message="Unable to retrieve the requested information.",
    )

    assert response.model_dump(mode="json") == {
        "status": status.value,
        "data": None,
        "message": "Unable to retrieve the requested information.",
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "success"},
        {"status": "not_found"},
        {"status": "error", "message": "   "},
        {
            "status": "error",
            "data": {"shipment_id": "SHP-1002"},
            "message": "Database error.",
        },
    ],
)
def test_tool_response_rejects_inconsistent_states(
    payload: dict[str, Any],
) -> None:
    with pytest.raises(ValidationError):
        ToolResponse.model_validate(payload)


def test_execute_read_returns_operation_response() -> None:
    conn = Mock(spec=psycopg.Connection)
    expected = ToolResponse(status=ToolStatus.SUCCESS, data=[])
    operation = Mock(return_value=expected)

    response = _execute_read(
        lambda: nullcontext(conn),
        operation,
        tool_name="test_tool",
    )

    assert response == expected
    operation.assert_called_once_with(conn)


@pytest.mark.parametrize(
    "error",
    [
        psycopg.OperationalError("Internal database error."),
        ValidationError.from_exception_data("Invalid data", []),
    ],
)
def test_execute_read_handles_expected_errors(
    error: Exception,
    caplog: pytest.LogCaptureFixture,
) -> None:
    conn = Mock(spec=psycopg.Connection)
    operation = Mock(side_effect=error)

    with caplog.at_level(logging.ERROR):
        response = _execute_read(
            lambda: nullcontext(conn),
            operation,
            tool_name="test_tool",
        )

    assert response.status == ToolStatus.ERROR
    assert response.data is None
    assert response.message == "Unable to retrieve the requested information."
    assert "Read operation failed in tool test_tool." in caplog.text


def test_execute_read_propagates_unexpected_errors() -> None:
    conn = Mock(spec=psycopg.Connection)
    operation = Mock(side_effect=RuntimeError("Unexpected programming error."))

    with pytest.raises(RuntimeError, match="Unexpected programming error"):
        _execute_read(
            lambda: nullcontext(conn),
            operation,
            tool_name="test_tool",
        )


def test_create_read_tools_registers_expected_tools() -> None:
    tools = create_read_tools()

    expected_names = {
        "get_shipment",
        "get_vehicle",
        "get_shipment_events",
        "get_delivery_constraints",
        "get_shipment_exceptions",
        "search_vehicles",
    }

    assert len(tools) == len(expected_names)
    assert {tool.name for tool in tools} == expected_names
    assert all(tool.description.strip() for tool in tools)


def test_read_tools_expose_expected_openai_schemas() -> None:
    expected_parameters = {
        "get_shipment": {"shipment_id"},
        "get_vehicle": {"vehicle_id"},
        "get_shipment_events": {"shipment_id"},
        "get_delivery_constraints": {"shipment_id"},
        "get_shipment_exceptions": {"shipment_id"},
        "search_vehicles": {
            "status",
            "location",
            "min_capacity_kg",
            "is_refrigerated",
            "unassigned_only",
            "limit",
            "offset",
        },
    }

    for tool in create_read_tools():
        definition = convert_to_openai_tool(tool)
        function = definition["function"]
        parameters = function["parameters"]

        assert definition["type"] == "function"
        assert function["name"] == tool.name
        assert function["description"]
        assert parameters["type"] == "object"
        input_schema = tool.get_input_schema()
        assert issubclass(input_schema, BaseModel)
        assert input_schema.model_json_schema()["additionalProperties"] is False
        assert set(parameters["properties"]) == expected_parameters[tool.name]

        expected_required = (
            set() if tool.name == "search_vehicles" else expected_parameters[tool.name]
        )

        assert set(parameters.get("required", [])) == expected_required
