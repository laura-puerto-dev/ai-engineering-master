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

Check the database container status:

```bash
docker compose ps
```

PostgreSQL uses a persistent Docker volume to preserve data between container restarts.

Stop the database container:

```bash
docker compose stop
```

### Testing

Run all tests:

```bash
uv run pytest
```

Run integration tests:

```bash
uv run pytest -m integration
```

Run tests that do not require external services:

```bash
uv run pytest -m "not integration"
```

Integration tests require a running PostgreSQL instance.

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
