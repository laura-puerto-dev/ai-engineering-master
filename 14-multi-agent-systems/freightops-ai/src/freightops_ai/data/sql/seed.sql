-- FreightOps AI synthetic operational data.
-- Simulation reference time: 2027-01-10 12:00:00 UTC.
-- All operational timestamps are expressed in UTC.
-- Seed data must not overwrite existing operational records.


-- ============================================================
-- Vehicles
-- ============================================================

INSERT INTO vehicles (
    vehicle_id,
    vehicle_type,
    capacity_kg,
    is_refrigerated,
    status,
    current_location,
    updated_at
)
VALUES
    (
        'VEH-001',
        'TRUCK',
        12000.00,
        FALSE,
        'IN_TRANSIT',
        'Guadalajara',
        '2027-01-10 11:00:00+00'
    ),
    (
        'VEH-002',
        'TRUCK',
        12000.00,
        TRUE,
        'BREAKDOWN',
        'Teruel',
        '2027-01-10 10:00:00+00'
    ),
    (
        'VEH-003',
        'TRUCK',
        15000.00,
        FALSE,
        'IN_TRANSIT',
        'Burgos',
        '2027-01-10 11:30:00+00'
    ),
    (
        'VEH-004',
        'TRUCK',
        10000.00,
        FALSE,
        'IN_TRANSIT',
        NULL,
        '2027-01-10 11:00:00+00'
    ),
    (
        'VEH-005',
        'TRUCK',
        12000.00,
        FALSE,
        'IN_TRANSIT',
        'Cuenca',
        '2027-01-10 11:00:00+00'
    ),
    (
        'VEH-006',
        'TRUCK',
        12000.00,
        TRUE,
        'AVAILABLE',
        'Teruel',
        '2027-01-10 08:00:00+00'
    ),
    (
        'VEH-007',
        'TRUCK',
        6000.00,
        TRUE,
        'AVAILABLE',
        'Teruel',
        '2027-01-10 08:00:00+00'
    ),
    (
        'VEH-008',
        'TRUCK',
        15000.00,
        FALSE,
        'AVAILABLE',
        'Teruel',
        '2027-01-10 08:00:00+00'
    ),
    (
        'VEH-009',
        'TRUCK',
        12000.00,
        TRUE,
        'AVAILABLE',
        'Madrid',
        '2027-01-10 08:00:00+00'
    ),
    (
        'VEH-010',
        'TRUCK',
        12000.00,
        TRUE,
        'MAINTENANCE',
        'Teruel',
        '2027-01-10 08:00:00+00'
    )
ON CONFLICT (vehicle_id) DO NOTHING;


-- ============================================================
-- Shipments
-- ============================================================

INSERT INTO shipments (
    shipment_id,
    vehicle_id,
    origin,
    destination,
    cargo_description,
    weight_kg,
    requires_refrigeration,
    status,
    planned_pickup_at,
    planned_delivery_at,
    estimated_delivery_at,
    actual_delivery_at,
    created_at,
    updated_at
)
VALUES
    (
        'SHP-1001',
        'VEH-001',
        'Madrid',
        'Barcelona',
        'Industrial components',
        9000.00,
        FALSE,
        'IN_TRANSIT',
        '2027-01-10 06:00:00+00',
        '2027-01-10 14:00:00+00',
        '2027-01-10 19:00:00+00',
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-10 11:00:00+00'
    ),
    (
        'SHP-1002',
        'VEH-002',
        'Valencia',
        'Zaragoza',
        'Refrigerated food products',
        8000.00,
        TRUE,
        'ON_HOLD',
        '2027-01-10 07:00:00+00',
        '2027-01-10 16:00:00+00',
        NULL,
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-10 10:15:00+00'
    ),
    (
        'SHP-1003',
        'VEH-003',
        'Bilbao',
        'Madrid',
        'Automotive spare parts',
        11000.00,
        FALSE,
        'IN_TRANSIT',
        '2027-01-10 07:00:00+00',
        '2027-01-10 13:00:00+00',
        '2027-01-10 16:30:00+00',
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-10 11:30:00+00'
    ),
    (
        'SHP-1004',
        'VEH-004',
        'Sevilla',
        'Madrid',
        'Consumer electronics',
        6000.00,
        FALSE,
        'IN_TRANSIT',
        '2027-01-10 06:00:00+00',
        '2027-01-10 17:00:00+00',
        NULL,
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-10 11:00:00+00'
    ),
    (
        'SHP-1005',
        'VEH-005',
        'Madrid',
        'Valencia',
        'Packaged consumer goods',
        7000.00,
        FALSE,
        'IN_TRANSIT',
        '2027-01-10 08:00:00+00',
        '2027-01-10 15:00:00+00',
        '2027-01-10 14:30:00+00',
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-10 11:00:00+00'
    )
ON CONFLICT (shipment_id) DO NOTHING;


-- ============================================================
-- Shipment events
-- ============================================================

INSERT INTO shipment_events (
    shipment_id,
    event_type,
    event_at,
    location,
    description,
    source,
    created_at
)
SELECT
    seed.shipment_id,
    seed.event_type,
    seed.event_at,
    seed.location,
    seed.description,
    seed.source,
    seed.event_at
FROM (
    VALUES
        -- SHP-1001: Delivery delay
        (
            'SHP-1001',
            'PICKUP_COMPLETED',
            TIMESTAMPTZ '2027-01-10 06:00:00+00',
            'Madrid',
            'Shipment collected successfully',
            'TMS'
        ),
        (
            'SHP-1001',
            'LOCATION_UPDATE',
            TIMESTAMPTZ '2027-01-10 09:00:00+00',
            'Guadalajara',
            'Vehicle location confirmed',
            'GPS'
        ),
        (
            'SHP-1001',
            'DELAY_REPORTED',
            TIMESTAMPTZ '2027-01-10 10:30:00+00',
            'Guadalajara',
            'Major traffic disruption reported',
            'DRIVER'
        ),
        (
            'SHP-1001',
            'ETA_UPDATE',
            TIMESTAMPTZ '2027-01-10 11:00:00+00',
            'Guadalajara',
            'Estimated delivery updated to 19:00 UTC',
            'TMS'
        ),

        -- SHP-1002: Vehicle breakdown
        (
            'SHP-1002',
            'PICKUP_COMPLETED',
            TIMESTAMPTZ '2027-01-10 07:00:00+00',
            'Valencia',
            'Refrigerated cargo collected',
            'TMS'
        ),
        (
            'SHP-1002',
            'LOCATION_UPDATE',
            TIMESTAMPTZ '2027-01-10 09:30:00+00',
            'Teruel',
            'Vehicle location confirmed',
            'GPS'
        ),
        (
            'SHP-1002',
            'VEHICLE_BREAKDOWN',
            TIMESTAMPTZ '2027-01-10 10:00:00+00',
            'Teruel',
            'Engine failure reported',
            'DRIVER'
        ),
        (
            'SHP-1002',
            'MANUAL_UPDATE',
            TIMESTAMPTZ '2027-01-10 10:15:00+00',
            'Teruel',
            'Shipment on hold awaiting replacement vehicle',
            'OPERATOR'
        ),

        -- SHP-1003: Delivery window conflict
        (
            'SHP-1003',
            'PICKUP_COMPLETED',
            TIMESTAMPTZ '2027-01-10 07:00:00+00',
            'Bilbao',
            'Shipment collected successfully',
            'TMS'
        ),
        (
            'SHP-1003',
            'LOCATION_UPDATE',
            TIMESTAMPTZ '2027-01-10 09:00:00+00',
            'Burgos',
            'Vehicle location confirmed',
            'GPS'
        ),
        (
            'SHP-1003',
            'DELAY_REPORTED',
            TIMESTAMPTZ '2027-01-10 10:30:00+00',
            'Burgos',
            'Road closure reported',
            'DRIVER'
        ),
        (
            'SHP-1003',
            'ETA_UPDATE',
            TIMESTAMPTZ '2027-01-10 11:30:00+00',
            'Burgos',
            'Estimated delivery updated to 16:30 UTC',
            'TMS'
        ),

        -- SHP-1004: Missing or conflicting information
        (
            'SHP-1004',
            'PICKUP_COMPLETED',
            TIMESTAMPTZ '2027-01-10 06:00:00+00',
            'Sevilla',
            'Shipment collected successfully',
            'TMS'
        ),
        (
            'SHP-1004',
            'LOCATION_UPDATE',
            TIMESTAMPTZ '2027-01-10 10:00:00+00',
            'Córdoba',
            'Vehicle location reported by GPS',
            'GPS'
        ),
        (
            'SHP-1004',
            'LOCATION_UPDATE',
            TIMESTAMPTZ '2027-01-10 10:00:00+00',
            'Ciudad Real',
            'Vehicle location reported by driver',
            'DRIVER'
        ),
        (
            'SHP-1004',
            'MANUAL_UPDATE',
            TIMESTAMPTZ '2027-01-10 11:00:00+00',
            NULL,
            'Current vehicle location and estimated delivery time could not be verified.',
            'OPERATOR'
        ),

        -- SHP-1005: Normal operation
        (
            'SHP-1005',
            'PICKUP_COMPLETED',
            TIMESTAMPTZ '2027-01-10 08:00:00+00',
            'Madrid',
            'Shipment collected successfully',
            'TMS'
        ),
        (
            'SHP-1005',
            'LOCATION_UPDATE',
            TIMESTAMPTZ '2027-01-10 10:30:00+00',
            'Cuenca',
            'Vehicle progressing as expected',
            'GPS'
        ),
        (
            'SHP-1005',
            'ETA_UPDATE',
            TIMESTAMPTZ '2027-01-10 11:00:00+00',
            'Cuenca',
            'Estimated delivery confirmed at 14:30 UTC',
            'TMS'
        )
) AS seed (
    shipment_id,
    event_type,
    event_at,
    location,
    description,
    source
)
WHERE NOT EXISTS (
    SELECT 1
    FROM shipment_events AS existing
    WHERE existing.shipment_id = seed.shipment_id
        AND existing.event_type = seed.event_type
        AND existing.event_at = seed.event_at
        AND existing.location IS NOT DISTINCT FROM seed.location
        AND existing.description = seed.description
        AND existing.source = seed.source
);


-- ============================================================
-- Delivery constraints
-- ============================================================

INSERT INTO delivery_constraints (
    shipment_id,
    window_start_at,
    window_end_at,
    requires_appointment,
    allows_rescheduling,
    notes,
    created_at,
    updated_at
)
VALUES
    -- SHP-1001: Original delivery window
    (
        'SHP-1001',
        '2027-01-10 13:00:00+00',
        '2027-01-10 15:00:00+00',
        FALSE,
        TRUE,
        'Original authorized delivery window.',
        '2027-01-09 08:00:00+00',
        '2027-01-09 08:00:00+00'
    ),

    -- SHP-1001: Alternative delivery window
    (
        'SHP-1001',
        '2027-01-11 08:00:00+00',
        '2027-01-11 12:00:00+00',
        FALSE,
        TRUE,
        'Alternative delivery window authorized by the consignee.',
        '2027-01-09 08:00:00+00',
        '2027-01-09 08:00:00+00'
    ),

    -- SHP-1002: Vehicle breakdown
    (
        'SHP-1002',
        '2027-01-10 15:00:00+00',
        '2027-01-10 20:00:00+00',
        FALSE,
        FALSE,
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-09 08:00:00+00'
    ),

    -- SHP-1003: Delivery window conflict
    (
        'SHP-1003',
        '2027-01-10 12:30:00+00',
        '2027-01-10 13:30:00+00',
        TRUE,
        FALSE,
        'Fixed warehouse appointment. Contact consignee to arrange a new slot.',
        '2027-01-09 08:00:00+00',
        '2027-01-09 08:00:00+00'
    ),

    -- SHP-1004: Missing or conflicting information
    (
        'SHP-1004',
        '2027-01-10 16:00:00+00',
        '2027-01-10 19:00:00+00',
        FALSE,
        TRUE,
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-09 08:00:00+00'
    ),

    -- SHP-1005: Normal operation
    (
        'SHP-1005',
        '2027-01-10 14:00:00+00',
        '2027-01-10 16:00:00+00',
        FALSE,
        FALSE,
        NULL,
        '2027-01-09 08:00:00+00',
        '2027-01-09 08:00:00+00'
    )
ON CONFLICT (
    shipment_id,
    window_start_at,
    window_end_at
) DO NOTHING;


-- ============================================================
-- Shipment exceptions
-- ============================================================

INSERT INTO shipment_exceptions (
    exception_id,
    shipment_id,
    exception_type,
    severity,
    status,
    description,
    detected_at,
    resolved_at,
    created_at,
    updated_at
)
VALUES
    -- SHP-1001: Delivery delay
    (
        'EXC-1001',
        'SHP-1001',
        'DELIVERY_DELAY',
        'MEDIUM',
        'OPEN',
        'Estimated delivery exceeds the original delivery window.',
        '2027-01-10 11:00:00+00',
        NULL,
        '2027-01-10 11:00:00+00',
        '2027-01-10 11:00:00+00'
    ),

    -- SHP-1002: Vehicle breakdown
    (
        'EXC-1002',
        'SHP-1002',
        'VEHICLE_BREAKDOWN',
        'CRITICAL',
        'OPEN',
        'Refrigerated vehicle immobilized due to engine failure.',
        '2027-01-10 10:00:00+00',
        NULL,
        '2027-01-10 10:00:00+00',
        '2027-01-10 10:00:00+00'
    ),

    -- SHP-1003: Delivery window conflict
    (
        'EXC-1003',
        'SHP-1003',
        'DELIVERY_WINDOW_CONFLICT',
        'HIGH',
        'OPEN',
        'Estimated delivery is incompatible with the confirmed warehouse appointment.',
        '2027-01-10 11:30:00+00',
        NULL,
        '2027-01-10 11:30:00+00',
        '2027-01-10 11:30:00+00'
    ),

    -- SHP-1004: Conflicting information
    (
        'EXC-1004',
        'SHP-1004',
        'CONFLICTING_INFORMATION',
        'HIGH',
        'OPEN',
        'GPS and driver reports provide conflicting vehicle locations.',
        '2027-01-10 10:00:00+00',
        NULL,
        '2027-01-10 10:00:00+00',
        '2027-01-10 10:00:00+00'
    ),

    -- SHP-1004: Missing information
    (
        'EXC-1005',
        'SHP-1004',
        'MISSING_INFORMATION',
        'HIGH',
        'OPEN',
        'Current vehicle location and estimated delivery time are unavailable.',
        '2027-01-10 11:00:00+00',
        NULL,
        '2027-01-10 11:00:00+00',
        '2027-01-10 11:00:00+00'
    )
ON CONFLICT (exception_id) DO NOTHING;
