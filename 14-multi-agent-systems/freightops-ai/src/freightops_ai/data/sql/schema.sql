CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id VARCHAR(20) PRIMARY KEY,
    vehicle_type TEXT NOT NULL,
    capacity_kg NUMERIC(10, 2) NOT NULL
        CHECK (capacity_kg > 0),
    is_refrigerated BOOLEAN NOT NULL DEFAULT FALSE,
    status TEXT NOT NULL
        CHECK (status IN (
            'AVAILABLE',
            'IN_TRANSIT',
            'BREAKDOWN',
            'MAINTENANCE'
        )),
    current_location TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE IF NOT EXISTS shipments (
    shipment_id VARCHAR(20) PRIMARY KEY,
    vehicle_id VARCHAR(20) REFERENCES vehicles(vehicle_id),
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    cargo_description TEXT NOT NULL,
    weight_kg NUMERIC(10, 2) NOT NULL
        CHECK (weight_kg > 0),
    requires_refrigeration BOOLEAN NOT NULL DEFAULT FALSE,
    status TEXT NOT NULL
        CHECK (status IN (
            'PLANNED',
            'IN_TRANSIT',
            'ON_HOLD',
            'DELIVERED',
            'CANCELLED'
        )),
    planned_pickup_at TIMESTAMPTZ NOT NULL,
    planned_delivery_at TIMESTAMPTZ NOT NULL,
    estimated_delivery_at TIMESTAMPTZ,
    actual_delivery_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (planned_delivery_at > planned_pickup_at)
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_shipments_active_vehicle
    ON shipments (vehicle_id)
    WHERE status IN ('PLANNED', 'IN_TRANSIT', 'ON_HOLD')
        AND vehicle_id IS NOT NULL;


CREATE TABLE IF NOT EXISTS shipment_events (
    event_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shipment_id VARCHAR(20) NOT NULL
        REFERENCES shipments(shipment_id),
    event_type TEXT NOT NULL
        CHECK (event_type IN (
            'PICKUP_COMPLETED',
            'LOCATION_UPDATE',
            'ETA_UPDATE',
            'DELAY_REPORTED',
            'VEHICLE_BREAKDOWN',
            'VEHICLE_REASSIGNED',
            'DELIVERY_RESCHEDULED',
            'DELIVERY_COMPLETED',
            'MANUAL_UPDATE'
        )),
    event_at TIMESTAMPTZ NOT NULL,
    location TEXT,
    description TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_shipment_events_shipment_event_at
    ON shipment_events (shipment_id, event_at DESC);


CREATE TABLE IF NOT EXISTS delivery_constraints (
    constraint_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shipment_id VARCHAR(20) NOT NULL
        REFERENCES shipments(shipment_id),
    window_start_at TIMESTAMPTZ NOT NULL,
    window_end_at TIMESTAMPTZ NOT NULL,
    requires_appointment BOOLEAN NOT NULL DEFAULT FALSE,
    allows_rescheduling BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (window_end_at > window_start_at),
    UNIQUE (shipment_id, window_start_at, window_end_at)
);


CREATE TABLE IF NOT EXISTS shipment_exceptions (
    exception_id VARCHAR(20) PRIMARY KEY,
    shipment_id VARCHAR(20) NOT NULL
        REFERENCES shipments(shipment_id),
    exception_type TEXT NOT NULL
        CHECK (exception_type IN (
            'DELIVERY_DELAY',
            'VEHICLE_BREAKDOWN',
            'DELIVERY_WINDOW_CONFLICT',
            'MISSING_INFORMATION',
            'CONFLICTING_INFORMATION'
        )),
    severity TEXT NOT NULL
        CHECK (severity IN (
            'LOW',
            'MEDIUM',
            'HIGH',
            'CRITICAL'
        )),
    status TEXT NOT NULL DEFAULT 'OPEN'
        CHECK (status IN (
            'OPEN',
            'IN_PROGRESS',
            'ESCALATED',
            'RESOLVED'
        )),
    description TEXT NOT NULL,
    detected_at TIMESTAMPTZ NOT NULL,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        (status = 'RESOLVED' AND resolved_at IS NOT NULL)
        OR
        (status <> 'RESOLVED' AND resolved_at IS NULL)
    ),
    CHECK (
        resolved_at IS NULL OR resolved_at >= detected_at
    ),
    UNIQUE (shipment_id, exception_id)
);

CREATE INDEX IF NOT EXISTS ix_shipment_exceptions_shipment_status
    ON shipment_exceptions (shipment_id, status);


CREATE TABLE IF NOT EXISTS action_audit_log (
    action_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shipment_id VARCHAR(20) NOT NULL
        REFERENCES shipments(shipment_id),
    exception_id VARCHAR(20),
    workflow_id TEXT NOT NULL,
    action_type TEXT NOT NULL
        CHECK (action_type IN (
            'REASSIGN_VEHICLE',
            'RESCHEDULE_DELIVERY'
        )),
    status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL'
        CHECK (status IN (
            'PENDING_APPROVAL',
            'APPROVED',
            'REJECTED',
            'EXECUTED',
            'FAILED'
        )),
    parameters JSONB NOT NULL
        CHECK (jsonb_typeof(parameters) = 'object'),
    reasoning TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    reviewed_by TEXT,
    reviewed_at TIMESTAMPTZ,
    review_notes TEXT,
    executed_at TIMESTAMPTZ,
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        (
            status = 'PENDING_APPROVAL'
            AND reviewed_by IS NULL
            AND reviewed_at IS NULL
        )
        OR
        (
            status <> 'PENDING_APPROVAL'
            AND reviewed_by IS NOT NULL
            AND reviewed_at IS NOT NULL
        )
    ),
    CHECK (
        (
            status = 'EXECUTED'
            AND executed_at IS NOT NULL
            AND result IS NOT NULL
        )
        OR
        (
            status <> 'EXECUTED'
            AND executed_at IS NULL
        )
    ),
    CHECK (
        status <> 'FAILED' OR error_message IS NOT NULL
    ),
    FOREIGN KEY (shipment_id, exception_id)
        REFERENCES shipment_exceptions(shipment_id, exception_id)
);

CREATE INDEX IF NOT EXISTS ix_action_audit_log_shipment_created_at
    ON action_audit_log (shipment_id, created_at DESC);

CREATE INDEX IF NOT EXISTS ix_action_audit_log_workflow
    ON action_audit_log (workflow_id);
