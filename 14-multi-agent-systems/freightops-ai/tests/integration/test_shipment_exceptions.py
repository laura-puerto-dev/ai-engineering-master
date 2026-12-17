from datetime import datetime, timedelta

import psycopg
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation

from tests.integration.helpers import (
    PICKUP_AT,
    insert_shipment,
    insert_shipment_exception,
)


@pytest.mark.integration
def test_insert_valid_shipment_exception(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)
    insert_shipment_exception(db_connection)

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT
                shipment_id,
                exception_type,
                severity,
                status,
                description,
                detected_at,
                resolved_at
            FROM shipment_exceptions
            WHERE exception_id = %s
            """,
            ("EXC-TEST-001",),
        )

        assert cur.fetchone() == (
            "SHP-TEST-001",
            "DELIVERY_DELAY",
            "HIGH",
            "OPEN",
            "Estimated delivery exceeds planned delivery",
            PICKUP_AT,
            None,
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    ("exception_type", "severity", "status"),
    [
        ("UNKNOWN", "HIGH", "OPEN"),
        ("DELIVERY_DELAY", "UNKNOWN", "OPEN"),
        ("DELIVERY_DELAY", "HIGH", "UNKNOWN"),
    ],
    ids=["invalid_type", "invalid_severity", "invalid_status"],
)
def test_shipment_exception_rejects_invalid_classification(
    db_connection: psycopg.Connection,
    exception_type: str,
    severity: str,
    status: str,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_shipment_exception(
            db_connection,
            exception_type=exception_type,
            severity=severity,
            status=status,
        )


@pytest.mark.integration
def test_shipment_exception_rejects_nonexistent_shipment(
    db_connection: psycopg.Connection,
) -> None:
    with pytest.raises(ForeignKeyViolation):
        insert_shipment_exception(
            db_connection,
            shipment_id="SHP-NONEXISTENT",
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    ("status", "resolved_at"),
    [
        ("OPEN", PICKUP_AT),
        ("IN_PROGRESS", PICKUP_AT),
        ("ESCALATED", PICKUP_AT),
        ("RESOLVED", None),
    ],
    ids=[
        "open_with_resolution",
        "in_progress_with_resolution",
        "escalated_with_resolution",
        "resolved_without_resolution",
    ],
)
def test_shipment_exception_rejects_inconsistent_resolution(
    db_connection: psycopg.Connection,
    status: str,
    resolved_at: datetime | None,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_shipment_exception(
            db_connection,
            status=status,
            resolved_at=resolved_at,
        )


@pytest.mark.integration
def test_shipment_exception_rejects_resolution_before_detection(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    with pytest.raises(CheckViolation):
        insert_shipment_exception(
            db_connection,
            status="RESOLVED",
            resolved_at=PICKUP_AT - timedelta(hours=1),
        )


@pytest.mark.integration
@pytest.mark.parametrize(
    "resolved_at",
    [
        PICKUP_AT,
        PICKUP_AT + timedelta(hours=2),
    ],
    ids=["immediate_resolution", "later_resolution"],
)
def test_insert_resolved_shipment_exception(
    db_connection: psycopg.Connection,
    resolved_at: datetime,
) -> None:
    insert_shipment(db_connection)

    insert_shipment_exception(
        db_connection,
        status="RESOLVED",
        resolved_at=resolved_at,
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT status, detected_at, resolved_at
            FROM shipment_exceptions
            WHERE exception_id = %s
            """,
            ("EXC-TEST-001",),
        )

        assert cur.fetchone() == (
            "RESOLVED",
            PICKUP_AT,
            resolved_at,
        )


@pytest.mark.integration
def test_shipment_can_have_multiple_exceptions(
    db_connection: psycopg.Connection,
) -> None:
    insert_shipment(db_connection)

    insert_shipment_exception(
        db_connection,
        exception_id="EXC-TEST-001",
        exception_type="VEHICLE_BREAKDOWN",
        severity="CRITICAL",
        description="Vehicle engine failure reported",
    )

    insert_shipment_exception(
        db_connection,
        exception_id="EXC-TEST-002",
        exception_type="DELIVERY_DELAY",
        severity="HIGH",
    )

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT exception_type, severity
            FROM shipment_exceptions
            WHERE shipment_id = %s
            ORDER BY exception_id
            """,
            ("SHP-TEST-001",),
        )

        assert cur.fetchall() == [
            ("VEHICLE_BREAKDOWN", "CRITICAL"),
            ("DELIVERY_DELAY", "HIGH"),
        ]
