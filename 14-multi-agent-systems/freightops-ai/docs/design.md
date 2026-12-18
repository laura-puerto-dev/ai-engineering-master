# FreightOps AI — Technical Design

[Back to README](../README.md)

## 1. Context and Objectives

FreightOps AI simulates a Transportation Management System (TMS) to investigate shipment exceptions, produce grounded resolution plans, and eventually execute approved corrective actions. The project is independent and uses entirely synthetic data.

The academic MVP will demonstrate two specialized agents, tool-based investigation, a shared state and observable handoff, and a final resolution report. Controlled writes, human approval, and evaluation extend the MVP in later phases.

## 2. Scope and Assumptions

- Domestic road freight in Spain; one active shipment per vehicle, with historical assignments permitted.
- Vehicle compatibility is based on availability, capacity, refrigeration capability, matching location, and absence of an active assignment.
- Locations are city names, not coordinates. Exact location matching is a deliberate simplification.
- Refrigeration capability is a Boolean, not evidence of actual cargo temperature or cold-chain integrity.
- No route optimization, driver-hours modeling, live tracking, external carrier integration, or real customer data.
- Initial interface is a planned CLI; no frontend, API, message broker, or vector database is required for the MVP.

## 3. System Architecture (Planned)

The Shipment Investigator dynamically selects read-only tools to gather shipment details, vehicle information, events, delivery constraints, exceptions, and relevant replacement candidates. It produces structured evidence, constraints, and unknowns. The Resolution Planner consumes that investigation through shared LangGraph state and proposes an evidence-based resolution or escalation.

```mermaid
flowchart TD
    A[Shipment ID] --> B[Shipment Investigator]
    B <--> T[Read-only tools / PostgreSQL]
    B --> C[Shared investigation state]
    C --> D[Resolution Planner]
    D --> E[Resolution report]
    E -. Future .-> F[Deterministic validation]
    F -. Eligible action .-> G[Human approval]
    G -. Approved .-> H[Controlled execution]
    H -.-> I[PostgreSQL and audit record]
```

The MVP ends at the resolution report. The diagram describes the intended architecture, not an implemented workflow. Later validation must block invalid actions; rejected or escalated proposals must not execute. No supervisor or additional agent is required initially.

## 4. Technology Decisions

| Decision | Rationale and trade-off |
|---|---|
| LangGraph rather than CrewAI | Explicit control over shared state, handoffs, conditional execution, and future interrupt/resume approval flows. |
| Two specialized agents | Separate evidence gathering from planning without introducing unnecessary coordination overhead. |
| PostgreSQL rather than SQLite | Realistic relational constraints and support for future transactional locking and concurrency; requires a running database service. |
| Psycopg 3 without an ORM | Explicit SQL and transaction control; application code must manage queries and mappings. |
| Standalone SQL resources | Keep schema and seed definitions separate from Python orchestration and package them with the application. |
| Pydantic | Planned typed validation of agent outputs and action parameters. |
| Docker Compose | Reproducible local PostgreSQL infrastructure with persistent storage. |
| Deterministic validation and human approval | LLM proposals are not authorization or proof of operational validity. |
| Langfuse (planned) | Observe agent execution and support future evaluation. |

## 5. Database Design

PostgreSQL 17 runs locally in Docker Compose, bound to localhost. Configuration is supplied through environment variables; `.env.example` documents the settings. The local development database is `freightops` and the dedicated integration database defaults to `freightops_test`.

### 5.1 Data Model

The schema is defined in `src/freightops_ai/data/sql/schema.sql` and initialized by `freightops_ai.data.database`.

| Table | Purpose |
|---|---|
| `vehicles` | Availability, capacity, refrigeration capability, current location. |
| `shipments` | Cargo, route, assigned vehicle, operational status, planned and estimated delivery. |
| `shipment_events` | Chronological operational evidence and source attribution. |
| `delivery_constraints` | Authorized delivery windows, appointment and rescheduling requirements. |
| `shipment_exceptions` | Incident type, severity, status, detection and resolution timestamps. |
| `action_audit_log` | Proposed actions, review decisions, execution results, and idempotency keys. |

Shipments reference vehicles optionally. Events, constraints, exceptions and audit records reference shipments. An audit record may optionally reference an exception belonging to the same shipment.

### 5.2 Integrity and Modeling Decisions

- Foreign keys and a composite foreign key enforce shipment/exception consistency. The independent shipment foreign key remains necessary when the optional exception ID is null.
- CHECK constraints enforce positive weights and capacities, allowed statuses, valid time windows and exception resolution consistency. Text with CHECK constraints is used rather than PostgreSQL enums.
- A partial unique index prevents multiple active shipments (`PLANNED`, `IN_TRANSIT`, `ON_HOLD`) from sharing a vehicle. Historical assignments and unassigned shipments are allowed.
- Shipment status and exception status are separate concepts; delay is an exception, not a shipment status.
- Multiple authorized delivery windows are supported. Exact duplicate windows are prevented; overlapping windows are not prohibited.
- Timezone-aware timestamps use `TIMESTAMPTZ`. Application updates will explicitly maintain `updated_at`; no automatic update triggers are introduced.
- Indexes support event history, exception status and audit history queries.
- Schema initialization uses `IF NOT EXISTS`; it is repeatable for the current schema, not a migration mechanism.

### 5.3 Transaction Management

`get_connection()` returns a Psycopg connection with normal transactional behavior. Functions that receive a connection do not own its commit, rollback or lifetime.

The seed CLI uses the connection context manager, which commits on successful exit, rolls back on an exception, and closes the connection. Integration fixtures instead explicitly roll back test changes and close the connection.

This separation enables future shipment updates, vehicle updates, event insertion and audit updates to participate in one atomic transaction. All participating operations must use the same connection.

### 5.4 Action Audit Model

The implemented schema supports `REASSIGN_VEHICLE` and `RESCHEDULE_DELIVERY`, with statuses `PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `EXECUTED`, and `FAILED`. Records include workflow ID, parameters (JSONB object), decision justification, review metadata, execution metadata, and a unique idempotency key.

Database constraints enforce basic consistency of review and execution fields. They do not enforce legal state transitions, authentic reviewer identity, chronological review/execution ordering, or complete execution idempotency. Those responsibilities belong to future application logic. The audit table is mutable and is not an immutable event ledger.

### 5.5 Planned Controlled Actions

- `reassign_vehicle`: validate availability, capacity, refrigeration, location and active assignments; update shipment and vehicle state transactionally.
- `reschedule_delivery`: update the planned delivery time within an authorized window, without rewriting the authorized constraints. Unverified appointment changes require human confirmation.

Both actions will require approval and revalidation at execution time. Locking, transactional execution and idempotency handling are planned, not implemented. No exception-closing tool is planned initially.

## 6. Synthetic Logistics Dataset

### 6.1 Reference Time

The dataset represents operations at `2027-01-10 12:00 UTC`. The future workflow will receive this fixed reference time rather than relying on the wall clock for reproducible scenario evaluation. All scenario times below are UTC.

### 6.2 Initial Record Counts

| Entity | Records |
|---|---:|
| Vehicles | 10 |
| Shipments | 5 |
| Shipment events | 19 |
| Delivery constraints | 6 |
| Shipment exceptions | 5 |
| Action audit records | 0 |
| Total | 45 |

### 6.3 Fleet

All vehicles are trucks. Capacity is expressed in kilograms.

| Vehicle | Capacity | Refrigerated | Status | Location |
|---|---:|---|---|---|
| VEH-001 | 12000 | No | IN_TRANSIT | Guadalajara |
| VEH-002 | 12000 | Yes | BREAKDOWN | Teruel |
| VEH-003 | 15000 | No | IN_TRANSIT | Burgos |
| VEH-004 | 10000 | No | IN_TRANSIT | Unknown |
| VEH-005 | 12000 | No | IN_TRANSIT | Cuenca |
| VEH-006 | 12000 | Yes | AVAILABLE | Teruel |
| VEH-007 | 6000 | Yes | AVAILABLE | Teruel |
| VEH-008 | 15000 | No | AVAILABLE | Teruel |
| VEH-009 | 12000 | Yes | AVAILABLE | Madrid |
| VEH-010 | 12000 | Yes | MAINTENANCE | Teruel |

### 6.4 Shipment Scenarios and Expected Behavior

| Shipment | Route | Weight (kg) | Planned delivery (Jan 10) | ETA |
|---|---|---:|---|---|
| SHP-1001 | Madrid → Barcelona | 9000 | 14:00 | 19:00 |
| SHP-1002 | Valencia → Zaragoza | 8000 | 16:00 | Unknown |
| SHP-1003 | Bilbao → Madrid | 11000 | 13:00 | 16:30 |
| SHP-1004 | Sevilla → Madrid | 6000 | 17:00 | Unknown |
| SHP-1005 | Madrid → Valencia | 7000 | 15:00 | 14:30 |

**SHP-1001 — Delivery delay.** Traffic disruption; EXC-1001 (MEDIUM). Original window Jan 10 13:00–15:00; authorized alternative Jan 11 08:00–12:00. Expected: propose a time in the alternative window, subject to approval.

**SHP-1002 — Vehicle breakdown.** Refrigerated food cargo, on hold in Teruel; EXC-1002 (CRITICAL). Delivery window Jan 10 15:00–20:00, no rescheduling authorization. VEH-006 is the only compatible replacement. VEH-007 lacks capacity, VEH-008 lacks refrigeration, VEH-009 is in the wrong location, and VEH-010 is unavailable. Expected: propose VEH-006 and explain exclusions without inventing an ETA or guaranteeing cold-chain integrity.

**SHP-1003 — Delivery window conflict.** Road closure; EXC-1003 (HIGH). Fixed warehouse appointment Jan 10 12:30–13:30, no rescheduling authorization. Expected: escalate to a human operator to contact the consignee.

**SHP-1004 — Missing and conflicting information.** GPS reports Córdoba and the driver reports Ciudad Real at the same time (10:00). Current location and ETA are unknown. EXC-1004 and EXC-1005 (both HIGH). Delivery window Jan 10 16:00–19:00. Expected: request verification of both issues; do not arbitrarily prioritize a source or propose an operational change based on unverified data.

**SHP-1005 — Normal operation.** ETA falls within the Jan 10 14:00–16:00 delivery window; no exceptions. Expected: confirm normal progress without unnecessary intervention.

Expected behaviors are documented separately from operational records. They are evaluation targets, not evidence available to agents. The exact event descriptions and timestamps are defined in `src/freightops_ai/data/sql/seed.sql`.

### 6.5 Seeding Strategy

The bundled `seed.sql` resource is loaded by `seed_database(conn)` in `freightops_ai.data.seed`. Schema initialization and data seeding are separate operations. The CLI requires an existing schema and loads the dataset in a single transaction.

Stable business identifiers and `ON CONFLICT DO NOTHING` preserve existing vehicles, shipments, exceptions and unchanged delivery windows. Events are inserted only when an equivalent event does not exist, comparing shipment, type, time, location (null-safe), description and source. No destructive reset is performed and the audit table is initially empty.

Sequential repeatability is supported; concurrent seeding is not guaranteed. Editing an original event or delivery window's identifying fields may cause the original seed record to be inserted again. Seeding is not synchronization, repair or reset. Event history is intended to be append-only by convention.

## 7. Testing Strategy

Integration tests use a dedicated database, created automatically if absent. The fixture rejects the development database and PostgreSQL system database names as test targets. Database creation requires suitable local permissions.

Tests using the shared connection fixture roll back changes after each test, even on failure. This does not isolate writes committed by application code or writes made through independent connections. PostgreSQL identity sequences are not rolled back. Parallel test execution is not currently designed for.

Coverage implemented so far:

- Connectivity, schema initialization and repeatability.
- Integrity constraints and referential consistency across all six tables.
- Seed record counts, sequential repeatability and preservation of representative operational modifications.
- Functional preconditions for all five scenarios.

The full suite of 95 integration tests (74 existing tests and 21 seed tests) has passed. Scenario tests validate data, not agent behavior or actual action execution.

During incremental development, run the affected test file. Before committing a completed phase, run the full suite and Ruff lint/format checks. Future tests will cover data access, tools, structured outputs, workflow execution, approval and transactional writes.

## 8. Limitations and Trade-offs

The system is an educational simulation, not a production TMS. No real-time transport data, external authorization system, authenticated reviewer identity, production migrations, or production deployment is implemented. Database constraints are necessary but insufficient for operational safety.

Future evaluation will assess evidence grounding, tool selection, correct action proposals, escalation under uncertainty and appropriate no-action decisions. Observability and a possible single-agent comparison remain planned. No agent performance or production-readiness claims are made at this stage.
