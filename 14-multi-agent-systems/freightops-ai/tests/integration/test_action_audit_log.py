from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

import psycopg
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation, UniqueViolation

from tests.integration.helpers import (
    PICKUP_AT,
    insert_action,
    insert_shipment,
    insert_shipment_exception,
)


@pytest.mark.integration
def test_insert_pending_action(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_action(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                action_id,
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
                executed_at,
                result,
                error_message
            FROM action_audit_log
            WHERE idempotency_key = %s
            """,
            ("ACTION-TEST-001",),
        )

        row = cur.fetchone()

        assert row is not None
        assert isinstance(row[0], UUID)
        assert row[1:] == (
            "SHP-TEST-001",
            None,
            "WF-TEST-001",
            "REASSIGN_VEHICLE",
            "PENDING_APPROVAL",
            {"vehicle_id": "VEH-TEST-002"},
            "Replace the vehicle due to a breakdown",
            "ACTION-TEST-001",
            None,
            None,
            None,
            None,
            None,
        )


@pytest.mark.integration
def test_action_rejects_invalid_action_type(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_action(
            db_connection,
            action_type="DELETE_SHIPMENT",
        )


@pytest.mark.integration
def test_action_rejects_invalid_status(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_action(
            db_connection,
            status="UNKNOWN",
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    "parameters",
    [
        ["VEH-TEST-002"],
        "VEH-TEST-002",
        123,
        True,
    ],
    ids=["array", "string", "number", "boolean"],
)
def test_action_rejects_non_object_parameters(
    db_connection: psycopg.Connection,
    parameters: Any,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_action(
            db_connection,
            parameters=parameters,
        )


@pytest.mark.integration
def test_insert_action_with_matching_exception(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_shipment_exception(db_connection)

    insert_action(
        db_connection,
        exception_id="EXC-TEST-001",
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT shipment_id, exception_id
            FROM action_audit_log
            WHERE idempotency_key = %s
            """,
            ("ACTION-TEST-001",),
        )

        assert cur.fetchone() == (
            "SHP-TEST-001",
            "EXC-TEST-001",
        )


@pytest.mark.integration
def test_action_rejects_nonexistent_shipment_without_exception(
    db_connection: psycopg.Connection,
) -> None:
    with pytest.raises(ForeignKeyViolation):
        insert_action(
            db_connection,
            shipment_id="SHP-NONEXISTENT",
            exception_id=None,
        )


@pytest.mark.integration
def test_action_rejects_nonexistent_exception(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(ForeignKeyViolation):
        insert_action(
            db_connection,
            exception_id="EXC-NONEXISTENT",
        )


@pytest.mark.integration
def test_action_rejects_exception_from_another_shipment(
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

    insert_shipment_exception(
        db_connection,
        shipment_id="SHP-TEST-002",
        exception_id="EXC-TEST-001",
    )

    with pytest.raises(ForeignKeyViolation):
        insert_action(
            db_connection,
            shipment_id="SHP-TEST-001",
            exception_id="EXC-TEST-001",
        )


@pytest.mark.integration
def test_action_rejects_duplicate_idempotency_key(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    insert_action(
        db_connection,
        idempotency_key="ACTION-TEST-001",
    )

    with pytest.raises(UniqueViolation):
        insert_action(
            db_connection,
            idempotency_key="ACTION-TEST-001",
        )


@pytest.mark.integration
def test_shipment_can_have_multiple_actions(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    insert_action(
        db_connection,
        idempotency_key="ACTION-TEST-001",
        action_type="REASSIGN_VEHICLE",
    )

    insert_action(
        db_connection,
        idempotency_key="ACTION-TEST-002",
        action_type="RESCHEDULE_DELIVERY",
        parameters={
            "planned_delivery_at": "2027-01-11T10:00:00Z",
        },
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT action_type, idempotency_key
            FROM action_audit_log
            WHERE shipment_id = %s
            ORDER BY idempotency_key
            """,
            ("SHP-TEST-001",),
        )

        assert cur.fetchall() == [
            ("REASSIGN_VEHICLE", "ACTION-TEST-001"),
            ("RESCHEDULE_DELIVERY", "ACTION-TEST-002"),
        ]


@pytest.mark.integration
@pytest.mark.parametrize(
    ("status", "reviewed_by", "reviewed_at"),
    [
        ("PENDING_APPROVAL", "operator-001", None),
        ("PENDING_APPROVAL", None, PICKUP_AT),
        ("PENDING_APPROVAL", "operator-001", PICKUP_AT),
        ("APPROVED", None, None),
        ("APPROVED", "operator-001", None),
        ("APPROVED", None, PICKUP_AT),
    ],
    ids=[
        "pending_with_reviewer",
        "pending_with_review_date",
        "pending_with_complete_review",
        "approved_without_review",
        "approved_without_review_date",
        "approved_without_reviewer",
    ],
)
def test_action_rejects_inconsistent_review(
    db_connection: psycopg.Connection,
    status: str,
    reviewed_by: str | None,
    reviewed_at: datetime | None,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_action(
            db_connection,
            status=status,
            reviewed_by=reviewed_by,
            reviewed_at=reviewed_at,
        )


@pytest.mark.integration
@pytest.mark.parametrize("status", ["APPROVED", "REJECTED"])
def test_insert_reviewed_action(
    db_connection: psycopg.Connection,
    status: str,
) -> None:
    insert_shipment(db_connection)

    insert_action(
        db_connection,
        status=status,
        reviewed_by="operator-001",
        reviewed_at=PICKUP_AT,
        review_notes="Action reviewed by operator",
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                status,
                reviewed_by,
                reviewed_at,
                review_notes,
                executed_at
            FROM action_audit_log
            WHERE idempotency_key = %s
            """,
            ("ACTION-TEST-001",),
        )

        assert cur.fetchone() == (
            status,
            "operator-001",
            PICKUP_AT,
            "Action reviewed by operator",
            None,
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    ("executed_at", "result"),
    [
        (None, None),
        (PICKUP_AT, None),
        (None, {"success": True}),
    ],
    ids=[
        "missing_execution_data",
        "missing_result",
        "missing_execution_date",
    ],
)
def test_executed_action_requires_execution_data(
    db_connection: psycopg.Connection,
    executed_at: datetime | None,
    result: dict[str, Any] | None,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_action(
            db_connection,
            status="EXECUTED",
            reviewed_by="operator-001",
            reviewed_at=PICKUP_AT,
            executed_at=executed_at,
            result=result,
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    "status",
    ["PENDING_APPROVAL", "APPROVED", "REJECTED", "FAILED"],
)
def test_non_executed_action_rejects_execution_date(
    db_connection: psycopg.Connection,
    status: str,
) -> None:
    insert_shipment(db_connection)

    reviewed_by = None if status == "PENDING_APPROVAL" else "operator-001"
    reviewed_at = None if status == "PENDING_APPROVAL" else PICKUP_AT
    error_message = "Execution failed" if status == "FAILED" else None

    with pytest.raises(CheckViolation):
        insert_action(
            db_connection,
            status=status,
            reviewed_by=reviewed_by,
            reviewed_at=reviewed_at,
            executed_at=PICKUP_AT,
            error_message=error_message,
        )


@pytest.mark.integration
def test_insert_executed_action(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    executed_at = PICKUP_AT + timedelta(minutes=5)

    result = {
        "success": True,
        "previous_vehicle_id": "VEH-TEST-001",
        "new_vehicle_id": "VEH-TEST-002",
    }

    insert_action(
        db_connection,
        status="EXECUTED",
        reviewed_by="operator-001",
        reviewed_at=PICKUP_AT,
        executed_at=executed_at,
        result=result,
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                status,
                reviewed_by,
                reviewed_at,
                executed_at,
                result,
                error_message
            FROM action_audit_log
            WHERE idempotency_key = %s
            """,
            ("ACTION-TEST-001",),
        )

        assert cur.fetchone() == (
            "EXECUTED",
            "operator-001",
            PICKUP_AT,
            executed_at,
            result,
            None,
        )


@pytest.mark.integration
def test_failed_action_requires_error_message(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_action(
            db_connection,
            status="FAILED",
            reviewed_by="operator-001",
            reviewed_at=PICKUP_AT,
        )


@pytest.mark.integration
def test_insert_failed_action(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    insert_action(
        db_connection,
        status="FAILED",
        reviewed_by="operator-001",
        reviewed_at=PICKUP_AT,
        error_message="Replacement vehicle is no longer available",
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                status,
                reviewed_by,
                reviewed_at,
                executed_at,
                result,
                error_message
            FROM action_audit_log
            WHERE idempotency_key = %s
            """,
            ("ACTION-TEST-001",),
        )

        assert cur.fetchone() == (
            "FAILED",
            "operator-001",
            PICKUP_AT,
            None,
            None,
            "Replacement vehicle is no longer available",
        )
