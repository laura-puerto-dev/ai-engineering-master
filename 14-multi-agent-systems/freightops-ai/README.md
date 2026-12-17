# FreightOps AI

An evidence-driven multi-agent system for shipment exception investigation and resolution planning.

## Overview

FreightOps AI explores how autonomous agents can assist transportation and logistics operators in investigating shipment exceptions, identifying viable resolutions, and executing approved corrective actions.

The project simulates a Transportation Management System (TMS) using synthetic operational data, providing agents with controlled access to shipments, vehicles, transportation events, delivery constraints, and shipment exceptions.

## Objectives

- Build a multi-agent workflow using LangGraph.
- Investigate shipment exceptions through tool-based access to operational data.
- Generate evidence-based resolution plans.
- Validate proposed actions against deterministic business rules.
- Require human approval before executing state-changing operations.
- Maintain traceability and auditability throughout the workflow.
- Evaluate agent reliability across different operational scenarios.

## Planned Architecture

The system consists of two specialized agents:

- **Shipment Investigator:** gathers operational evidence, identifies relevant constraints, and detects missing or conflicting information.
- **Resolution Planner:** analyzes the investigation results and proposes appropriate corrective actions.

The planned workflow includes deterministic validation, human-in-the-loop approval, and controlled action execution.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| Dependency management | uv |
| Agent orchestration | LangGraph |
| LLM integration | LangChain / OpenAI |
| Data validation | Pydantic |
| Database | PostgreSQL |
| Database driver | Psycopg 3 |
| Infrastructure | Docker Compose |
| Interface | CLI |
| Testing | Pytest |
| Code quality | Ruff |
| Observability (planned) | Langfuse |


## Database Design

FreightOps AI uses PostgreSQL as the persistence layer for a simulated Transportation Management System (TMS).

The database schema is defined in a standalone SQL resource (`src/freightops_ai/data/sql/schema.sql`) and initialized through Python using Psycopg.

| Table | Purpose |
|---|---|
| `vehicles` | Vehicle availability, capacity, refrigeration capabilities, and location. |
| `shipments` | Shipment details, vehicle assignments, status, and delivery schedules. |
| `shipment_events` | Chronological history of shipment-related events. |
| `delivery_constraints` | Authorized delivery windows and appointment requirements. |
| `shipment_exceptions` | Operational incidents, severity, status, and resolution information. |
| `action_audit_log` | Proposed actions, human review decisions, execution results, and idempotency keys. |

The schema incorporates several data integrity mechanisms:

- Foreign keys and composite foreign keys to maintain referential consistency.
- Check constraints to enforce valid statuses, positive weights, and temporal consistency.
- A partial unique index to prevent multiple active shipments from being assigned to the same vehicle.
- JSONB fields for action parameters and execution results.
- Unique idempotency keys to prevent duplicate action records.
- Indexes supporting shipment investigation and action history queries.

The action audit model is designed to support future human-in-the-loop approval and controlled execution of operational actions.

Business-level validation, action state transitions, and transactional execution will be implemented in subsequent development phases.


## Getting Started

### Prerequisites

- Python 3.12
- uv
- Docker and Docker Compose

### Installation

Install the project dependencies:

```bash
uv sync
```

Create a local `.env` file from `.env.example` and adjust the configuration if needed.

### Database

Start the PostgreSQL container:

```bash
docker compose up -d
```

Check that the database is running and healthy:

```bash
docker compose ps
```

Initialize the database schema:

```bash
uv run python -m freightops_ai.data.database
```

The initialization process creates the required tables, constraints, and indexes. It can be safely repeated without recreating existing tables or deleting data.

PostgreSQL data is persisted in a Docker named volume.

To stop the database without removing its data:

```bash
docker compose stop
```

### Testing

The project currently includes **74 passing integration tests** covering database connectivity, schema initialization, and data integrity across all six tables.

Integration tests run against a dedicated PostgreSQL database (`freightops_test`), isolated from the development database.

The test database is automatically created when needed. The PostgreSQL container must be running, and the configured database user must have permission to create databases.

Database integrity tests use transaction rollback to isolate test data and prevent changes from persisting between tests.

Run the complete test suite:

```bash
uv run pytest
```

Run integration tests only:

```bash
uv run pytest -m integration
```

Run non-integration tests only:

```bash
uv run pytest -m "not integration"
```

Unit tests will be introduced as the application and agent components are implemented.

### Code Quality

Check linting:

```bash
uv run ruff check .
```

Check formatting:

```bash
uv run ruff format --check .
```


## Project Status

🚧 Under active development.

- [x] Project definition
- [x] Project setup
- [x] PostgreSQL infrastructure and database schema
- [x] Database integration tests and isolated test environment
- [ ] Logistics data layer
- [ ] Read-only agent tools
- [ ] Shipment Investigator agent
- [ ] Resolution Planner agent
- [ ] Multi-agent orchestration
- [ ] Academic MVP
- [ ] Write tools and action validation
- [ ] Human-in-the-loop and controlled execution
- [ ] Observability and evaluation
- [ ] Final documentation

## About

This project is being developed as part of Module 14 — Multi-Agent Systems of the AI Engineering Master's program at The Power Education.

It is an independent educational and portfolio project. All operational data is synthetic.
