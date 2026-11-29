# Execution plan — Pista

> **Living** document: it shows what is done and what is left. The spec (what and why) is in `PROJECT_BRIEF.md`; this file is the how and the status.
>
> **How to use it**
> - `[ ]` pending · `[x]` done · `👤` requires manual execution or human approval.
> - A box is ticked `[x]` only once its check has passed (tests green or evidence generated) **and the verification output has been reviewed**.
> - When a phase ends: quality checks green (from Phase 1 on), update "Current status", add a line to the log and **stop until the human review is done**.
> - If a task changes scope, change it here and in the brief; no new tasks without agreeing on them first.
> - `Rxx` IDs refer to the requirements checklist (brief, section 2).

## Current status

- **Current phase:** 0 — Feasibility
- **Next step:** review the provider terms and the Interactions API documentation
- **Blockers:** none

---

## Phase 0 — Feasibility (1–1.5 h active)

- [ ] 👤 Re-check the Gemini API terms and decide the tier for this project's own (synthetic-data) real API calls (brief, section 4)
- [ ] 👤 Approve real smoke calls for this phase
- [ ] Throwaway script in `scripts/feasibility/`: image + audio in one call with `MULTIMODAL_MODEL_ID` → text (R03, R04)
- [ ] Throwaway script in `scripts/feasibility/`: text → audio with `TTS_MODEL_ID`, saved as a playable `.wav`; list Spanish voices (R06)
- [ ] Deep Research from documentation only, **without starting a research task**: SDK version, method signatures, documented states, result and source format, published cost and duration (R12–R15)
- [ ] Document, as a **dated reference only** (not activated in this project), the provider conditions/costs/requirements a future real (non-synthetic) use would need to satisfy (brief, section 4)
- [ ] Estimate the cost of one real Deep Research run from published pricing; separately check whether the Interactions API exposes any real spend-control mechanism (cancellation, budget/quota caps), distinct from the client's polling limits (`MAX_POLL_ATTEMPTS`/`MAX_POLL_SECONDS`), which only bound the client's wait and do not cancel the task or cap its cost — feeds the F4 authorization decision (brief, section 9)
- [ ] Provisional polling values chosen and justified
- [ ] Items that need a real run listed as [VERIFY F4]
- [ ] Scripts use inline dependency metadata (PEP 723), run with `uv run`; no quality tooling required in this phase
- [ ] `docs/feasibility.md` written; every `[VERIFY F0]` in the brief resolved
- [ ] 👤 Human review and commit

## Phase 1 — Skeleton and inputs (1 h active)

- [ ] uv project (Python 3.12) with ruff, strict mypy and pytest; `integration` marker excluded by default in `pyproject.toml` (`addopts`)
- [ ] `config.py` + `.env.example` with every variable in the brief (R07, R12)
- [ ] First real test: config loads, validates and rejects invalid values
- [ ] Storage layout `data/samples/`, `data/demo/`, `data/private/` (brief, section 4)
- [ ] `.gitignore`: `data/private/`, `data/demo/` contents, `*.sqlite`, `*.sqlite-wal`, `*.sqlite-shm`, `*.sqlite-journal`, and `research_runs/run.lock` permanently
- [ ] `scripts/generate_inputs.py`: synthetic textbook-style page PNG + synthetic adult audio ≤ 30 s, with no names or identifying annotations (R03, R04)
- [ ] Second synthetic case for the second thread (Biology & Geology)
- [ ] Fictional 1º ESO exam dictionary, with one exam-preparation demo question (R10)
- [ ] 👤 Approve the final research prompt and record it in the brief
- [ ] 👤 Human review and commit

## Phase 2 — Multimodal + TTS (1.5–2 h active)

- [ ] `validation.py`: magic bytes, size limits, audio ≤ 30 s, corrupt files; path and `thread_id` checks
- [ ] Protocol + Gemini client for `understand`, with structured output (R03–R05)
- [ ] Protocol + Gemini client for TTS, writing `.wav` under the storage root (R06)
- [ ] `spoken_summary` ≤ 3 sentences validation (retry once → truncate)
- [ ] Failure handling: multimodal error message; TTS failure still returns text
- [ ] Tests with fakes for all of the above
- [ ] `scripts/smoke_multimodal.py` and `scripts/smoke_tts.py`: validate our implementation against the real API
- [ ] 👤 Run the real smoke tests and listen to the audio
- [ ] 👤 Human review and commit

## Phase 3 — Graph and memory (2–2.5 h active)

- [ ] The six coaching evaluation cases of the brief (section 8) written in `docs/evaluation/` **before** the coach prompt
- [ ] `state.py`: persistent state vs per-turn `current`, reset every turn; text and paths only (R09)
- [ ] Router proposal with structured output (R11)
- [ ] `authorize` node in plain code; session settings outside LLM-writable state (R11)
- [ ] `tools.py`: read-only `get_exam` validated with Pydantic (R10)
- [ ] `coach` node applying the coaching rules (brief, section 5); `spoken_summary` addressed to the parent
- [ ] SQLite checkpointer + one `thread_id` per conversation (R08)
- [ ] Session question limit enforced in code
- [ ] Research route ends in a stub: routing and authorization validated here; full flow in Phase 4
- [ ] Tests: authorization, three routes (research via stub), tool validation, thread isolation, the four turn cases, `current` reset, failure keeps previous exercise, checkpoint free of bytes and base64
- [ ] `scripts/run_cli.py` working end to end (R02)
- [ ] 👤 Approve and try a full conversation in the terminal (real API calls)
- [ ] 👤 Human review and commit

## Phase 4 — Deep Research (1.5–2 h active + remote wait)

- [ ] `ResearchClient` protocol + real client (Interactions API) (R12)
- [ ] `FakeResearchClient` in `tests/` only, incl. ambiguous start error (R17)
- [ ] `start_research`: re-checks authorization, `background=True`, `interaction_id` persisted at once (R13)
- [ ] `poll_research`: re-checks authorization, same id, max attempts and max seconds (R14)
- [ ] completed / failed / timed_out; `timed_out` keeps the id and can be resumed (R15)
- [ ] `scripts/run_real_research.py` with `start` (atomic lock create, refuses if any lock exists, id persisted at once, `starting_unknown` stops for review) and `resume` (requires a valid id); no override flag (R16)
- [ ] Replace the Phase 3 stub with the real research branch
- [ ] Replay mode: no research API calls, labelled as a previous run, explicit message when no result exists, names its topic for other requests (R16)
- [ ] Research replies: `completed` summarised from the stored report with sources; `failed`/`timed_out` use fixed templates
- [ ] Tests: three outcomes, same id, `start` never twice, atomic lock, existing lock refuses start, `resume` requires a valid id, ambiguous start not retried, replay makes no API calls, fixed templates on failure
- [ ] 👤 **Approve and manually launch the single real research run** (only with everything above green)
- [ ] Published result, sources, duration and available cost data saved in `research_runs/`; lock stays out of git (R16)
- [ ] [VERIFY F4] items documented in `docs/feasibility.md`
- [ ] 👤 Human review and commit

## Phase 5 — Evidence and delivery (1.5 h active)

- [ ] 👤 Approve the real calls, then `scripts/run_evidence.py` builds the final evidence in `evidence/` from synthetic data only: two threads, tool use in exam preparation, research (replay), audio (R18)
- [ ] 👤 Approve the real calls, then run the six evaluation cases, incl. actionability; results documented, failures included
- [ ] Project README: problem, architecture, decisions and trade-offs, how to run, testing and evaluation, results and evidence, known limitations, future work; implemented vs planned clearly separated
- [ ] Requirements traceability review: verify evidence for every `Rxx`
- [ ] Root README table updated
- [ ] 👤 Human review and submission

Local web and O2 (section 3 of the brief) are possible evolutions of a separate, later project, not phases of this plan.

---

## Log

One line per closed phase or relevant change (date · what · why).

- 2026-11-27 · Plan created from `PROJECT_BRIEF.md`.
- 2026-11-29 · Repo docs translated to English; product language stays Spanish.
- 2026-11-29 · Users changed from students to parents: Gemini API terms require users to be 18+ and forbid clients directed at minors.
- 2026-11-29 · Review incorporated: no real research in F0, run lock without override, code-side authorization, untrusted inputs, unified storage, evaluation defined before the prompt.
- 2026-11-29 · Decided: on explicit request, the parent gets the solution after the hint, clearly labelled.
- 2026-11-29 · Second review: lock split into start/resume, replay without API calls, per-turn state reset, spoken summary addressed to the parent, F3 research stub, evaluation adapted to adults.
- 2026-11-29 · Final coherence fixes; design phase closed.
- 2026-11-29 · Brief contrasted against the official assignment (no discrepancies) and against `05-langgraph`/`policy-consultant` for reusable patterns. Four decisions closed: `config.py` uses pydantic-settings; the real research run has no fixed program budget, so F0 documents pricing, a cost estimate and real spend-control mechanisms (distinct from client polling limits) for the F4 authorization decision; the six coaching evaluation cases are documented in a single Markdown with a fixed field structure; this deliverable is synthetic-only and finished at Phase 5 — Phases 6–7 (local web, O2) move out of this project's commitment, documented only as possible evolutions of a separate future project whose own architecture is not designed here.
