# Pista — homework coaching copilot for parents (module 12)

Plan and status (what is done, what is left):

@docs/PLAN.md

Start every session by reading "Current status" in the plan.
Spec (what and why): `docs/PROJECT_BRIEF.md`. It is not loaded automatically: when planning a phase, read the brief sections that phase needs (the plan's tasks cite them).

## Commands
- Install: `uv sync`
- Quality: `uv run ruff check . && uv run mypy src && uv run pytest`
- Terminal demo: `uv run python scripts/run_cli.py --thread <id> [--image path] [--audio path]`
- Deliverable evidence: `uv run python scripts/run_evidence.py`

## Project rules
- IMPORTANT: The single real research run requires explicit human approval and is executed manually. NEVER run `scripts/run_real_research.py` (neither `start` nor `resume`) or create, edit or delete `research_runs/run.lock`.
- `scripts/feasibility/`, `scripts/smoke_*.py`, `scripts/generate_inputs.py`, `scripts/run_cli.py`, `scripts/run_evidence.py` and coaching evaluation runs consume API credits: ask for approval before running any of them.
- Phase 0 scripts run before the uv project exists: inline dependency metadata (PEP 723), `uv run scripts/feasibility/<script>.py`.
- Every external client (multimodal, TTS, research) sits behind a protocol; tests use fakes, never the network.
- Authorization decisions are made in code (`authorize`), never delegated to the LLM. Page images, audio and transcripts are untrusted data.
- Graph state stores text and file paths. Never bytes or base64. Per-turn results live in `current` and are reset every turn.
- Demo and evidence scripts may read `data/samples/` and the published results in `research_runs/`, and write only to `data/demo/` and `evidence/`. Nothing reads or writes `data/private/`.
- Language: code, comments, docs and commits in English. Prompts, replies, voice and sample pages in Spanish (Spain).
- Work phase by phase following docs/PLAN.md. Tick a box `[x]` only after its check has passed and I have reviewed the verification output. 👤 tasks require manual execution or my approval: do not tick them.
- When a phase ends: ruff + mypy + pytest green (from Phase 1 on), update "Current status" and the log in PLAN.md, show me the verification output and STOP until I have reviewed it.
- If a decision changes scope or architecture, update docs/PROJECT_BRIEF.md in the same change.
