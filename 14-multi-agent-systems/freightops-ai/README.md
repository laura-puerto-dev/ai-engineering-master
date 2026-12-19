# FreightOps AI

An evidence-driven multi-agent system for shipment exception investigation and resolution planning.

## Overview

FreightOps AI explores how autonomous agents can assist transportation and logistics operators in investigating shipment exceptions, identifying viable resolutions, and executing approved corrective actions.

The project simulates a Transportation Management System (TMS) using synthetic operational data stored in PostgreSQL.

## Key Features

- **Implemented:** PostgreSQL schema, synthetic logistics scenarios, repeatable data seeding, typed Pydantic models, a read-only data repository with filtered and paginated vehicle search, six read-only agent tools with structured responses, and isolated integration tests.
- **Planned:** autonomous tool-based investigation, evidence-based resolution planning, deterministic action validation, human approval, controlled execution, and agent evaluation.

## Planned Architecture

Two specialized agents collaborate through a shared LangGraph state:

- **Shipment Investigator:** gathers operational evidence, identifies constraints, and detects missing or conflicting information.
- **Resolution Planner:** analyzes the investigation and proposes corrective actions.

The initial MVP focuses on investigation and planning. Subsequent phases will introduce deterministic validation, human-in-the-loop approval, and transactional action execution.

## Technology Stack

| Component | Technology |
|---|---|
| Language and dependencies | Python 3.12, uv |
| Agent orchestration | LangGraph |
| Agent tools | LangChain Core |
| LLM integration | LangChain / OpenAI |
| Data validation | Pydantic |
| Persistence | PostgreSQL 17, Psycopg 3 |
| Infrastructure | Docker Compose |
| Interface (planned) | CLI |
| Testing and quality | Pytest, Ruff |
| Observability (planned) | Langfuse |

## Example Scenarios

| Shipment | Scenario | Expected behavior |
|---|---|---|
| SHP-1001 | Delivery delay | Propose an authorized alternative delivery window. |
| SHP-1002 | Vehicle breakdown | Identify a compatible replacement vehicle. |
| SHP-1003 | Delivery window conflict | Escalate to a human operator. |
| SHP-1004 | Missing and conflicting information | Request verification before proposing changes. |
| SHP-1005 | Normal operation | Confirm normal progress without unnecessary actions. |

All five scenarios have been manually validated at the tool level. These are target agent behaviors, not yet validated agent capabilities.

## Getting Started

### Prerequisites

- Python 3.12, uv
- Docker and Docker Compose

### Installation

```bash
uv sync
```

Create a local `.env` file from `.env.example` and adjust the configuration if needed.

### Database Setup

Start PostgreSQL and check its health:

```bash
docker compose up -d
docker compose ps
```

Initialize the schema and load the synthetic dataset:

```bash
uv run python -m freightops_ai.data.database
uv run python -m freightops_ai.data.seed
```

The seed command supports repeatable sequential execution without duplicating unchanged seed records. It is not a database reset. Data persists in a Docker named volume.

Stop PostgreSQL without removing its data:

```bash
docker compose stop
```

### Testing

The project currently includes **343 passing tests (194 unit tests and 149 integration tests)** covering data model validation, database connectivity, schema integrity, synthetic data seeding, scenario consistency, repository queries, tool input and response contracts, read-only transaction enforcement, error handling, and tool registration and schema conversion.

Integration tests require a running PostgreSQL instance and a database user with permission to create the dedicated test database (`freightops_test` by default).

```bash
uv run pytest
uv run pytest tests/unit
uv run pytest -m integration
```

Run only the synthetic dataset tests:

```bash
uv run pytest tests/integration/test_seed.py
```

Run only the agent tool tests:

```bash
uv run pytest tests/unit/test_tools.py tests/integration/test_read_tools.py
```

### Code Quality

```bash
uv run ruff check .
uv run ruff format --check .
```

## Documentation

See the [Technical Design](docs/design.md) for architectural decisions, database design, scenario details, transaction management, testing strategy, and limitations.

## Project Status

Under active development.

- [x] Project definition
- [x] Project setup
- [x] PostgreSQL infrastructure and database schema
- [x] Database integration tests and isolated test environment
- [x] Synthetic logistics dataset and scenario validation
- [x] Logistics data layer
- [x] Read-only agent tools
- [ ] Shipment Investigator agent
- [ ] Resolution Planner agent
- [ ] Multi-agent orchestration
- [ ] Academic MVP
- [ ] Write tools and action validation
- [ ] Human-in-the-loop and controlled execution
- [ ] Observability and evaluation
- [ ] Final documentation

## About

Developed as part of Module 14 — Multi-Agent Systems of the AI Engineering Master's program at The Power Education.

This is an independent educational and portfolio project. All operational data is synthetic.
