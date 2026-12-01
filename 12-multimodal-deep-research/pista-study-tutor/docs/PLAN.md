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

- **Current phase:** 1 — Skeleton and inputs (closed, commit pending)
- **Next step:** 👤 start Phase 2 — Multimodal + TTS, when authorized
- **Blockers:** none
- **Decisions taken (F0)** (full rationale in `docs/feasibility.md`, provider adaptations also in `PROJECT_BRIEF.md` §6.6/§6.7): Deep Research and TTS use OpenAI (Responses API; `gpt-4o-mini-tts`, voice `alloy`) instead of Gemini — the project never activates Gemini billing, and Gemini's free tier either couldn't be confirmed to cover Deep Research or has no TTS model at all for this account. Multimodal understanding stays on Gemini's free tier (`gemini-3.8-flash`), confirmed working; one multimodal call is enough for `understand`.
- **Decisions taken (F1)** (detail in `PROJECT_BRIEF.md` §1/§6.5/§6.6/§6.9, `scripts/assets/NOTICE.md`): `RESEARCH_MODEL_ID=gpt-6.2-astra` set as a provisional default — final model (also considering `gpt-6.2-sol`) confirmed in F4 against real availability/cost; fictional exam calendar lives in `src/pista/exams.py` (data only, imported unchanged by `tools.py` in F3); the Deep Research prompt is approved and fixed in brief §6.6; the second synthetic case (Biology & Geology) is approved as a secondary scenario to verify thread isolation (R08); `scripts/generate_inputs.py` bundles a licensed `DejaVuSans.ttf` (`scripts/assets/`) instead of guessing an OS font path, reuses the Fase 0 Geography audio unchanged, and only loads API credentials when the Biology audio actually needs to be synthesized.

---

## Phase 0 — Feasibility (1–1.5 h active)

- [x] 👤 Re-check the Gemini API terms and decide the tier for this project's own (synthetic-data) real API calls (brief, section 4) — decided: free tier for multimodal (`docs/feasibility.md` §1–2)
- [x] 👤 Check whether Gemini's free tier supports Deep Research via the AI Studio billing panel — result: not determinable (`docs/feasibility.md` §8)
- [x] 👤 Approve real smoke calls for this phase — approved; ran against Gemini (multimodal) and OpenAI (TTS)
- [x] Throwaway script in `scripts/feasibility/smoke_multimodal.py`: image + audio in one call with `MULTIMODAL_MODEL_ID` → text (R03, R04) — ran successfully, see `docs/feasibility.md` §5
- [x] Throwaway script in `scripts/feasibility/smoke_tts.py`: text → audio with `TTS_MODEL_ID`, saved as playable `.wav`; voice candidates generated and one chosen (R06) — see `docs/feasibility.md` §5
- [x] Deep Research from documentation only, **without starting a research task** (R12–R15 adapted) — see `docs/feasibility.md` §6–§8
- [x] Document, as a **dated reference only** (not activated in this project), the provider conditions/costs/requirements a future real (non-synthetic) use would need to satisfy (brief, section 4) — `docs/feasibility.md` §1
- [x] Estimate the cost of one real Deep Research run and check spend-control mechanisms beyond `cancel()` — feeds the F4 authorization decision (brief, section 9) — `docs/feasibility.md` §9–§10
- [x] Provisional polling values chosen and justified — `docs/feasibility.md` §11
- [x] Items that need a real run listed as [VERIFY F4] — `docs/feasibility.md` §12
- [x] Scripts use inline dependency metadata (PEP 723), run with `uv run`; no quality tooling required in this phase
- [x] `docs/feasibility.md` written; every `[VERIFY F0]` in the brief resolved
- [x] 👤 Human review and commit

## Phase 1 — Skeleton and inputs (1 h active)

- [x] uv project (Python 3.12) with ruff, strict mypy and pytest; `integration` marker excluded by default in `pyproject.toml` (`addopts`)
- [x] `config.py` + `.env.example` with every variable in the brief (R07, R12)
- [x] First real test: config loads, validates and rejects invalid values
- [x] Storage layout `data/samples/`, `data/demo/`, `data/private/` (brief, section 4)
- [x] `.gitignore`: `data/private/`, `data/demo/` contents, `*.sqlite`, `*.sqlite-wal`, `*.sqlite-shm`, `*.sqlite-journal`, and `research_runs/run.lock` permanently
- [x] `scripts/generate_inputs.py`: synthetic textbook-style page PNG + synthetic adult audio ≤ 30 s, with no names or identifying annotations (R03, R04); the page must not reveal the exercise's solution, and generated text must not be clipped (check visually)
- [x] Second synthetic case for the second thread (Biology & Geology)
- [x] Fictional 1º ESO exam dictionary, with one exam-preparation demo question (R10)
- [x] 👤 Approve the final research prompt and record it in the brief
- [x] 👤 Human review and commit

## Phase 2 — Multimodal + TTS (1.5–2 h active)

- [ ] `validation.py`: magic bytes, size limits, audio ≤ 30 s, corrupt files; path and `thread_id` checks
- [ ] Protocol + Gemini client for `understand`, with structured output (R03–R05)
- [ ] Protocol + OpenAI client for TTS (`gpt-4o-mini-tts`; adapted from Gemini, R06 — see `docs/feasibility.md`), writing `.wav` under the storage root; request Spanish (Spain), a natural/warm/calm tone, if the model supports style instructions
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

- [ ] `ResearchClient` protocol + real client (OpenAI Responses API, `background=true` + `web_search`; adapted from R12's Gemini Interactions API reference — see `PROJECT_BRIEF.md` §2/§6.6 and `docs/feasibility.md`)
- [ ] `FakeResearchClient` in `tests/` only, incl. ambiguous start error (R17) — also covers `cancel()` behaviour; the real `cancel()` is never exercised against the single real run (R17, F0 decision). Note: fakes verify our code's handling, not the provider's real behaviour.
- [ ] `start_research`: re-checks authorization, `background=True`, SDK auto-retries disabled (`max_retries=0` — the run lock alone does not stop internal SDK retries), response id persisted at once (R13)
- [ ] 👤 Verify the OpenAI account-level hard spend limit actually exists and behaves as documented (dashboard check, no API call) before relying on it as the F4 safety net (`docs/feasibility.md` §10/§12)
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
- 2026-11-29 · Deep Research and TTS providers changed from Gemini to OpenAI (Responses API; `gpt-4o-mini-tts`) — justified adaptation of R12/R06, not an unmet requirement. Multimodal stays on Gemini, confirmed working; one multimodal call is enough for `understand`. Full rationale and the empirical TTS-model discovery: `docs/feasibility.md`; `PROJECT_BRIEF.md` §6.6/§6.7 updated accordingly.
- 2026-11-30 · F0 review: documentation de-duplicated across `PROJECT_BRIEF.md`/`PLAN.md`/`feasibility.md` (cross-references instead of repeated justifications); voice chosen (`alloy`); polling justification corrected (both limits are real, latency counts); hard spend limit and `max_tool_calls` reliability moved to `[VERIFY F4]` instead of assumed; added F4 tasks (`max_retries=0` on `start`, verify hard spend limit for real); smoke scripts fixed to read `MULTIMODAL_MODEL_ID`/`TTS_MODEL_ID` after `load_dotenv()` (previously read at import time, before `.env` was loaded); `smoke_tts.py` intentionally keeps three candidate voices for the selection test, not a leftover; WAV format checked locally with `wave`, duration estimated from file size as a one-off spot-check, not a general method (`docs/feasibility.md` §5).
- 2026-11-30 · Phase 0 reviewed and closed; committed.
- 2026-12-01 · Phase 1 implemented: uv project (`ruff` lint `select = ["E","F","I","B","UP","SIM"]`; `mypy --strict` with the `pydantic.mypy` plugin; `pytest` with the `integration` marker declared and excluded by default via `addopts = ["-m", "not integration", "--strict-markers"]`); `config.py` (`pydantic-settings`, `SecretStr` for both API keys, blank-value and positive-int validators, `hide_input_in_errors=True`); `.env.example` with `RESEARCH_MODEL_ID=gpt-6.2-astra` as a provisional default (final choice, also considering `gpt-6.2-sol`, confirmed in F4); `src/pista/exams.py` fictional exam calendar (immutable `MappingProxyType`, includes the `GH-T3` demo entry, deliberately omits any `MAT-*` entry for a future "valid format, not found" test case); storage layout (`data/samples/`, `data/demo/README.md`); `.gitignore` re-verified with `git check-ignore -v` (unchanged from F0, already correct).
- 2026-12-01 · `scripts/generate_inputs.py` built and reviewed. Review found two problems, both fixed before closing the phase: (1) the synthetic pages revealed the exercises' answers (Geography listed each river's vertiente; Biology's instruction implied a function list to match against) — fixed by listing river names only and rewriting the Biology instruction to "Indica qué función cumple cada una de estas estructuras celulares."; (2) `ImageFont.load_default()` renders no accented-Spanish glyphs (á, é, í, ó, ú, ñ shown as empty boxes) — fixed by bundling `DejaVuSans.ttf` under `scripts/assets/` instead of guessing an OS-installed font path, with its exact embedded copyright/license text extracted verbatim into `scripts/assets/LICENSE-DejaVuSans.txt` and `NOTICE.md` noting that publishing on GitHub is itself redistribution under that license. Also refactored so `get_settings()`/the OpenAI client are only constructed inside the Biology-audio branch, when synthesis is actually needed — verified by moving `.env` aside and clearing the API-key env vars: page regeneration with existing audio still exits 0, no credentials touched. Geography audio reused unchanged from Fase 0 (no API call); Biology audio synthesized once via a real, approved OpenAI TTS call (~10.8 s estimated).
- 2026-12-01 · Deep Research prompt approved and fixed in `PROJECT_BRIEF.md` §6.6: expanded during review to also assess the strength/applicability of evidence to this age group, provide actionable examples of when to escalate support, and require verifiable references (DOI/URL). §6.6's `[VERIFY F4]` list corrected at the same time: `cancel()` removed from it, since the standing decision is to never exercise the real `cancel()` against the single research run — tested only via `FakeResearchClient`.
- 2026-12-01 · Config tests hardened on review: `test_api_keys_never_appear_in_repr_or_str` parametrized over both keys; added `test_credential_value_never_appears_in_validation_error_when_another_field_fails` (a valid credential must not leak into `ValidationError` text when an unrelated field fails); `hide_input_in_errors=True` documented, in a `config.py` comment and in the tests, as covering only `str(ValidationError)` — confirmed empirically that `.errors()` still returns the raw input by default unless called with `include_input=False`, so the claim is scoped accordingly rather than implying full coverage.
- 2026-12-01 · Phase 1 verification: `uv run ruff check .`, `uv run mypy src` and `uv run mypy scripts/generate_inputs.py` all clean; `uv run pytest` → 27 passed; `uv run pytest --markers` confirms `integration` registered and `-m integration --collect-only -q` collects 0 (none marked yet, exclusion verified by command, no self-failing test added); `git check-ignore -v` confirms the five required `.gitignore` rules; `git status` shows only the expected new/modified files — no `.env`, no `data/private/`, no caches, no leftover temp files. Phase 1 reviewed and approved; commit pending (F2 not started, awaiting authorization).
