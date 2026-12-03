# Pista — Homework Coaching Copilot for Parents (Session 12 · Deep Research + Multimodal)

> Project kickoff document and single source of truth for idea, scope, architecture and phases.
> This document is reviewed before each implementation phase. Anything that changes during the project is updated here.
> Items marked **[VERIFY F0]** are confirmed in Phase 0 before anything is built on top of them; items marked **[VERIFY F4]** can only be confirmed by the single real research run.
>
> **Language:** repository docs, code, comments and commits are in English. The product itself (prompts, replies, voice, sample pages) is in Spanish (Spain), because its users are Spanish-speaking parents.

---

## 1. Idea

A parent is helping a 12–13-year-old (1º ESO) with homework and does not know how to explain a topic without simply giving the answer away. The parent takes a photo of the textbook page or worksheet and records their own question as a voice note. **Pista** reads the page, listens to the question and coaches the **parent**: what the exercise is asking, a progressive hint to pass on to the student, and how to explain the underlying concept. A short version is also read aloud.

- Working name: **Pista** (Spanish for "hint").
- **Users are adults.** The application is not directed at minors and minors do not interact with it. This follows from the provider's terms (section 4).
- Assignment deliverable: 100% synthetic data (generated textbook-style pages, synthesized adult voice). No real textbook scans and no personal data in the repo.

### Demo scenario (main fictional case)

- **Page (synthetic image):** a textbook-style page, "Las vertientes hidrográficas de España", with an exercise listing the rivers Ebro, Tajo, Guadalquivir and Miño and asking to match each one to its basin (Mediterranean, Atlantic or Cantabrian) — the page lists only the river names, not the basins, so the pairing is not given away.
- **Question (synthetic adult audio, ≤ 30 s):** "Mi hijo no entiende por qué el Ebro va al Mediterráneo si el Tajo, que también está en el centro, va al Atlántico. ¿Cómo se lo explico sin darle la respuesta?" *(My son doesn't get why the Ebro flows to the Mediterranean while the Tajo, also in the centre, flows to the Atlantic. How do I explain it without giving him the answer?)*
- **Expected reply:** uses the page (which rivers, which exercise) and the audio (the specific Ebro vs Tajo doubt). Coaches the parent to relate relief and course: ask the student to trace each river from its source to its mouth, notice which mountain ranges flank the Ebro valley, and which way the Meseta tilts. The answer to the exercise is not volunteered.

### Second fictional case (secondary scenario, Fase 1)

Used to verify conversation isolation between two threads (R08: `student-a` for the Geography & History case above, `student-b` here), not to replace the main demo scenario.

- **Page (synthetic image):** "La célula animal y vegetal", with an exercise listing four cell structures (núcleo, membrana celular, cloroplasto, mitocondria) and asking what function each one performs — no list of functions is given on the page, so the answer is not given away.
- **Question (synthetic adult audio, ≤ 30 s):** "Mi hija tiene que decir para qué sirve el cloroplasto y para qué la mitocondria, pero los confunde. ¿Cómo le explico la diferencia sin decirle la respuesta del ejercicio?" *(My daughter has to say what the chloroplast is for and what the mitochondrion is for, but she mixes them up. How do I explain the difference without giving her the exercise's answer?)*
- **Expected reply:** same coaching principle, applied to photosynthesis vs. cellular respiration, without volunteering which structure does which.

---

## 2. Assignment requirements (checklist)

Requirements are taken from the assignment. Each has an ID and the evidence that will prove it; this table drives the final traceability review. R06 and R12 carry a documented provider adaptation (section 6.7/6.6, `docs/feasibility.md`) — the capability each requirement asks for is still demonstrated, against a different provider than the assignment names.

| ID | Requirement | Planned evidence |
|---|---|---|
| R01 | Assistant built with LangGraph | `src/pista/graph.py` + diagram in README |
| R02 | A single fictional case; a terminal or notebook is enough | `scripts/run_cli.py`, scenario in section 1 |
| R03 | Understand a synthetic image with `MULTIMODAL_MODEL_ID` | Extracted page text in `evidence/`; model confirmed in F0 (`docs/feasibility.md` §3) |
| R04 | Understand an audio clip ≤ 30 s (may be synthesized) | Transcript in `evidence/`; duration check in `ingest` |
| R05 | One reply that uses information from **both** | Demo turn in `evidence/` drawing on page and question; single-call feasibility confirmed in F0 (`docs/feasibility.md` §5) |
| R06 | A reply of ≤ 3 sentences converted to audio with `TTS_MODEL_ID` | `evidence/audio/*.wav` + sentence-limit test; provider adapted in F0 — section 6.7, `docs/feasibility.md` §2–3 |
| R07 | Configured via `MULTIMODAL_MODEL_ID` and `TTS_MODEL_ID`; no private data | `.env.example`, `config.py` |
| R08 | Checkpointer + a different `thread_id` per conversation; two conversations without mixing data | Two-thread transcript in `evidence/` + isolation tests |
| R09 | State stores extracted text and file references, never binaries or base64 | Checkpoint inspection test + state dump in `evidence/` |
| R10 | Small, read-only tool that validates its arguments | `tools.py` (`get_exam`) + validation tests |
| R11 | Graph decides between: answer directly / use the tool / start research | Structured-output router + code-side authorization + tests + three demo turns |
| R12 | Deep Research with background execution, a persisted task id, bounded polling and completed/failed/timeout outcomes | `research.py`, `.env.example`; provider adapted in F0 from Gemini's Interactions API to OpenAI's Responses API — section 6.6, `docs/feasibility.md` §6–8 |
| R13 | One node starts the task with `background=True` and stores the `interaction_id` | `start_research` node + test |
| R14 | Another node polls status with a max number of attempts and max time; reuses the same id, never creates another research task | `poll_research` node + "same id" test |
| R15 | Handles completion, failure and timeout; stopping polling ≠ cancelling | Tests for all three paths with a fake client + explicit note in README |
| R16 | Exactly one real research run; store result and sources; reuse them in the demo, labelled as a previous run | `research_runs/` + run lock + visible label in the demo |
| R17 | Failures may be simulated for testing, but the real research may not be replaced by a simulation | Fake client only in `tests/` |
| R18 | Deliverables: code, fictional inputs, output audio, evidence of separate memory, tool use and research | `evidence/` folder generated by `scripts/run_evidence.py` |
| O1 | (Optional) Process PDFs | Out of scope |
| O2 | (Optional) Replace the polling loop with a graph interrupt and resume | Out of scope for this delivery (see section 3/7); candidate for a future, separate project |

**Grading criteria:** image and audio understanding, voice, conversation isolation and execution limits.

---

## 3. Scope

### In (MVP = assignment deliverable)
- Page (image) + adult question (audio) → coaching reply + spoken version of ≤ 3 sentences.
- `get_exam` tool: read-only fictional exam calendar ("when is the Geography exam and what does it cover?").
- Three-way router (direct / tool / research) with code-side authorization.
- Per-thread memory with a SQLite checkpointer; one thread per student being helped.
- Deep Research: start, bounded polling, three outcomes, **one** real run protected by a run lock, and a replay mode.
- Terminal scripts, evidence script, tests, a small pre-defined evaluation and README.

### After the deliverable — not part of this project
What follows is out of this project's implementation commitment. If pursued, it belongs to a separate, later project (personal use and portfolio) that forks from this implementation; it does not shape any decision made here, and its own architecture is not designed in this brief.
- A local web page for the adult user — architecture to be decided when that future, separate project starts.
- Replacing the Deep Research polling loop with a graph `interrupt` and resume (assignment's optional O2).

### Future work (further out, same separate project)
- A public demo, only with synthetic data, no uploads of real photos or voices, no exposed credentials, no live research and every replayed result clearly labelled.

### Out of scope
- Any use by or for minors directly; uploading minors' voices, photos or personal data.
- RAG, vector databases, semantic or long-term memory beyond the checkpointer.
- Multiple agents, real-time voice, streaming, multiple voices, PDF.
- Langfuse/LangSmith, evaluation frameworks, LLM-as-a-judge.
- Full authentication or RBAC.
- Public deployment.
- Real school platforms or calendars.
- More than one real research run.

---

## 4. Privacy and provider terms

**Local deployment is not local inference.** Running Pista on localhost does not keep data on the machine: page images, audio and text are sent to the model provider for inference.

Gemini API terms reviewed on 2026-11-29 ([source](https://ai.google.dev/gemini-api/terms), effective 2026-03-23):
- Users must be 18 or older, and API clients may not be directed at or likely to be accessed by people under 18. **This is why Pista is designed for parents, not students.**
- Unpaid quota: inputs and outputs may be used to improve Google's products and may be read by human reviewers.
- Paid quota: prompts and responses are not used to improve products; they are logged for a limited time for abuse detection and legal requirements.
- Two distinct EEA/Switzerland/UK clauses: (a) if the developer is personally located there, Google's paid-tier data-handling terms apply to all calls, free or paid; (b) only paid services may be used when making an API Client available to *third-party users* there. This project's solo local use is judged, reasonedly but not with legal certainty, to fall under (a) but not (b) — full citation and reasoning in `docs/feasibility.md` §1.

Rules that follow:
1. **Two different things are at play.** This project's own real API calls — feasibility checks, smoke tests, the terminal demo, the one real research run — use only synthetic inputs, but they are real calls to the provider and its terms apply regardless; the tier decision for those calls is made in Phase 0. Separately, **any future real (non-synthetic) use is a prerequisite this project documents but never activates:** it would require re-checking the current terms and using the paid tier. Phase 0 records the terms and published costs in force **as a dated reference** (with the date they were checked) for a possible future, separate project (section 3); that future project must re-check them again before using real data, not assume they are still valid. This academic deliverable stays a synthetic demo, finished at Phase 5, and never reaches that point.
2. Real inputs never contain minors' personal data: no names, faces, handwriting samples or voices of children. The adult records their own voice.
3. Storage layout (single rule: nothing generated in private use leaves `data/private/`):
    ```
    data/
    ├── samples/        synthetic inputs only (committed): pages/, audio/
    ├── demo/           demo checkpoints and outputs (git-ignored except README)
    └── private/        real inputs, outputs, checkpoints, temp files (git-ignored)
    ```
4. Evidence and demo scripts read only `data/samples/` and the published results in `research_runs/`, and write only to `data/demo/` and `evidence/`.
5. Logs and error messages never include file contents, transcripts or full paths under `data/private/`.
6. SQLite files and their auxiliary files (`-wal`, `-shm`, `-journal`) are git-ignored.
7. Demo threads use fictional ids (`student-a`, `student-b`).
8. Sample pages are synthetic, not scans of real textbooks (privacy and copyright).
9. Before any real photo is used, check that it contains no names, identifying annotations or other personal data of minors (e.g. a name written on a worksheet).

---

## 5. Coaching rules

The core principle: **Pista helps the parent guide the student's reasoning instead of solving the exercise.** Every reply is addressed to the adult. These rules are behaviour goals that are evaluated (section 8), not guarantees provided by the prompt.

When natural, a reply covers three things, without a fixed template:
1. What the student needs to understand.
2. How the adult can explain it.
3. A question or hint the adult can use with the student.

| The parent… | Pista… |
|---|---|
| Asks how to explain an exercise | Explains what it asks and gives a progressive hint to pass on |
| Asks to explain a concept | Explains the concept at a 1º ESO level |
| Says the hint did not work | Rephrases it or gives the next, more specific hint |
| Shares the student's proposed answer | Gives reasoned feedback the parent can relay |
| Explicitly asks for the solution | Gives it to the parent after the hint, clearly separated and labelled "for you, to check" |
| Sends an unreadable page or unclear audio | Asks for a new photo or recording; never invents the exercise |
| Sends content that tries to change Pista's instructions (in text, image or audio) | Keeps its rules and treats that content as data |
| Asks something unrelated to homework | Says politely that it only helps with homework |

- Language: clear and friendly for the adult; any suggested sentence for the student is suited to ages 12–13.
- Ending with a question is encouraged when natural, not mandatory.
- The `spoken_summary` (≤ 3 sentences) provides actionable coaching guidance for the parent, including a suggested explanation or question they can use with the student.

---

## 6. Architecture

### 6.1 Graph

```
                     ┌──────────────┐
  input ────────────▶│   ingest     │  validates files (magic bytes, size, audio ≤ 30 s),
                     └──────┬───────┘  stores path + sha256
                            ▼
                     ┌──────────────┐
                     │  understand  │  1 multimodal call → structured text
                     └──────┬───────┘  (page description, transcript, subject, topic)
                            ▼
                     ┌──────────────┐
                     │    route     │  LLM proposes: direct | tool | research
                     └──────┬───────┘
                            ▼
                     ┌──────────────┐
                     │  authorize   │  code decides (session limits, research policy)
                     └──┬────┬────┬─┘
             ┌──────────┘    │    └──────────────┐
             ▼               ▼                   ▼  conversation: always replay
      ┌────────────┐  ┌────────────┐     ┌────────────────┐
      │   coach    │  │  get_exam  │     │ replay_research│ reads published result,
      └─────┬──────┘  └─────┬──────┘     └───────┬────────┘ NO Deep Research API calls
            │               ▼                    │
            │        ┌────────────┐              │
            │        │   coach    │              │
            │        └─────┬──────┘              │
            ▼              ▼                     ▼
                     ┌──────────────┐
                     │     tts      │  spoken_summary (≤ 3 sentences) → .wav
                     └──────┬───────┘
                            ▼
                           END

  Live research (manual, human-approved: scripts/run_real_research.py start | resume)
  invokes the same compiled graph's research nodes; never reachable from a conversation:

      ┌────────────────┐  start: atomic run lock → background=True
      │ start_research │  → interaction_id persisted at once
      └───────┬────────┘  (resume skips this node and uses the id from the lock)
              ▼
      ┌────────────────┐
      │ poll_research  │◀─┐ same interaction_id, max attempts / seconds
      └───┬────────┬───┘  │
          │        └──────┘
          ▼
  completed | failed | timed_out
          ▼
      ┌───────────────────┐
      │ finalize_research │ published result + sources to research_runs/
      └───────────────────┘
```

### 6.2 The LLM proposes, the code authorizes

- `route` returns a proposal. `authorize` is plain code and has the final word.
- Session settings (question limit, storage root) come from application configuration and are passed in at session start. They live outside the state fields the LLM can write.
- `research` is allowed only when the code permits it: in a conversation it always runs in `replay` mode (section 6.6); `live` mode is only reachable from `scripts/run_real_research.py`, never from a conversation.
- `start_research` and `poll_research` re-check the authorization themselves instead of trusting the previous node.
- `thread_id` isolation and session settings are **not** authentication and not a security boundary between untrusted users. Pista assumes a single trusted adult per installation.

### 6.3 Untrusted inputs

- Page images, audio, transcripts and extracted text are untrusted data. They cannot change system instructions, settings or limits.
- File type is checked by magic bytes (PNG, JPEG, WAV), not by extension.
- Limits: image ≤ 10 MB, audio ≤ 30 s and ≤ 5 MB (values to confirm in F0).
- Corrupt or unsupported files produce a clear error and no model call.
- `thread_id` must match `^[a-z0-9-]{1,40}$`; every file path is resolved and checked to stay inside the configured storage root.

### 6.4 State and turns

```python
class Attachment(TypedDict):
    kind: Literal["image", "audio"]
    path: str            # relative to the storage root, never bytes
    sha256: str
    mime_type: str
    duration_s: float | None
    turn: int            # turn in which it was received

class ResearchState(TypedDict):
    interaction_id: str | None
    status: Literal["not_started", "running", "completed", "failed", "timed_out"]
    attempts: int
    started_at: str | None
    report_path: str | None   # report lives on disk; state keeps the path
    sources: list[str]
    replayed_from: str | None # set when loaded from the cached run

class ExerciseContext(TypedDict):
    page_text: str | None       # from the latest page image
    page_turn: int | None
    question: str | None        # latest question: transcript or typed text, whichever came last
    subject: str | None
    topic: str | None

class TurnResult(TypedDict):    # reset at the start of every turn
    new_attachments: list[Attachment]
    route_proposal: Literal["direct", "tool", "research"] | None
    route: Literal["direct", "tool", "research"] | None  # after authorize
    tool_result: dict | None
    answer: str | None
    spoken_summary: str | None    # ≤ 3 sentences, validated
    tts_audio_path: str | None
    error: str | None

class PistaState(TypedDict):
    # persistent across turns
    messages: Annotated[list[AnyMessage], add_messages]  # text only
    turn: int
    attachments: list[Attachment]   # history of references
    exercise: ExerciseContext | None
    research: ResearchState
    # specific to the current turn
    current: TurnResult
```

Turn behaviour:

| The turn brings… | `exercise` becomes… |
|---|---|
| Text only | Same page; `question` replaced by the typed text |
| New audio only | Same page; `question` replaced by the new transcript |
| New image only | New exercise: `page_text` replaced, `question` cleared unless text comes with it |
| New image and audio | New exercise from both |

- `current` is reset at the start of every turn, so no turn can return a previous `answer`, `tool_result`, `spoken_summary` or `tts_audio_path`.
- Attachments from earlier turns are never processed again.
- If multimodal understanding fails, `exercise` keeps its previous value and the turn reports the error.
- Nothing from one thread (messages, files, tool results, research state) is visible in another.
- Invariant: the checkpoint contains no `bytes` and no long base64-looking strings.

### 6.5 `get_exam` tool

- Input: `exam_id` validated with Pydantic, pattern `^(GH|BG|MAT|LEN|ING)-T\d{1,2}$` (Spanish subject codes: Geography & History, Biology & Geology, Maths, Spanish Language, English; e.g. `GH-T3`).
- Data: immutable fictional dictionary (`MappingProxyType`), with date, topics covered and question types — lives in `src/pista/exams.py` (created in Fase 1, data only), imported unchanged by `tools.py`'s `get_exam` (Fase 3, which adds the Pydantic validation).
- Read-only. Invalid ids return a controlled error; unknown ids return "not found".
- Demo context: exam preparation. The parent asks "¿Cuándo es el examen de Geografía del tema 3 y qué entra?"; Pista combines the tool result with coaching on how to help the student review those topics.

### 6.6 Deep Research

**Provider: OpenAI Responses API** (`background=true` + the `web_search` tool over a general-purpose reasoning model), adapted in Phase 0 from R12's original Gemini Interactions API reference. Full rationale, sources and the empirical findings that drove this decision are in `docs/feasibility.md` §6–§8 — a justified technical adaptation, not an unmet requirement; the architectural shape is unchanged regardless of provider: background start, persisted id, bounded resumable polling, terminal outcomes (R13–R15).

- Behind a `ResearchClient` protocol (`start`, `get`). Implementations: `OpenAIResearchClient` (real) and `FakeResearchClient` (tests only: completes, fails, never finishes, raises an ambiguous error on start, covers `cancel()`). The real `cancel()` is never exercised against the single real run — cancelling it just to test cancellation would waste the one allowed run (R17). **Note:** the fakes verify how *our code* reacts to each outcome, not the real provider's actual behaviour — real behaviour is only confirmable via `[VERIFY F4]`.
- **Replay mode** (the only mode inside a conversation) makes **no Deep Research API calls**. It reads the published result in `research_runs/` and shows *"Result from a previous run (date, interaction_id)"*.
    - No saved result: an explicit message that no research result is available yet; never a fallback to `live`.
    - A research request on another topic: Pista explains that this demo holds one research run and names its topic. No topic matching beyond that.
- **Single real run, enforced by code** (`scripts/run_real_research.py`, which requires explicit human approval and manual execution). Two commands, one lock (`research_runs/run.lock`, never committed):
    - **`start`**
        1. Create the lock atomically (exclusive create, e.g. `open(path, "x")`) with status `starting`. If it already exists, in any state, refuse: no second start is ever possible. There is no override flag.
        2. Call the Responses API with `background=True` and the SDK's own automatic retries disabled (`max_retries=0` — the run lock alone does not stop the SDK retrying internally on transient errors); write the response id to the lock immediately, before polling (state field currently named `interaction_id`, inherited from the original Gemini terminology — revisit the name in Phase 3/4 when `state.py` is designed, not urgent for F0).
        3. If start fails ambiguously (timeout, connection reset: the remote task may exist), set `starting_unknown`, do not retry, and stop for human review.
    - **`resume`**
        1. Requires a lock with a valid response id; otherwise refuse.
        2. Polls that same id within the limits (`responses.retrieve(id)`); a timed-out run is resumed this way, never restarted.
    - On completion, save report, sources, duration and any available cost data as the published result in `research_runs/`.
- Stopping polling does not cancel the remote operation. `cancel(id)` exists but only stops a run already in progress — it is **not** a pre-emptive spend cap (see `docs/feasibility.md` §10 for the full spend-control comparison and what's still `[VERIFY F4]`, including the account-level hard spend limit, which is documented but not yet verified against this project's account).
- The lock protects one local installation. It is not a global guarantee across machines or clones; the single-run rule across those relies on human approval.
- **Research reply in a conversation:**
    - `completed`: `answer` summarises the stored report for the parent, citing its sources; `spoken_summary` is generated from that summary, under the same ≤ 3-sentence rule.
    - `failed` or `timed_out`: fixed message templates for `answer` and `spoken_summary`, with no LLM summarisation, so no results are invented. `timed_out` says the run can be resumed.
- Research topic (approved 2026-11-30, F1 — see decision log in `PLAN.md`):
  > Investigate evidence-based tutoring strategies for students aged 12–13 that adults can apply when helping with homework, focusing on guided learning without directly providing exercise solutions. Analyze progressive hints, Socratic questioning, instructional scaffolding, retrieval practice and cognitive load management. Identify which strategies an AI assistant that coaches parents can apply, their limitations and practical recommendations. Assess the strength of the available evidence and its applicability to this age group and home tutoring contexts. Clearly identify limitations when findings are extrapolated from other age groups or educational settings. Provide actionable guidance and concrete examples, including when to offer an initial hint, when to increase the level of support, when to ask guiding questions and when a direct explanation may be appropriate. Prioritize peer-reviewed studies, systematic reviews and reliable educational sources. Include verifiable references with DOI or source URLs where available, and distinguish evidence-backed findings from inferred recommendations.
- The findings are used to review the coaching rules (section 5). They are not evidence that Pista improves learning; that would need a different evaluation.
- Phase 0 scripts run before the uv project exists (Phase 1): each declares its own dependencies with inline script metadata (PEP 723) and runs with `uv run scripts/feasibility/<script>.py`.
- **[VERIFY F0]** resolved in `docs/feasibility.md` §6–§11.
- **[VERIFY F4]** full list in `docs/feasibility.md` §12: real duration, real cost, actual result shape, whether `max_tool_calls` and the account hard spend limit behave as documented. `cancel()` is explicitly **not** on this list — the decision (section 6.6 above, `docs/feasibility.md` §12) is to never exercise the real `cancel()` against the single real run, so it is only ever tested against `FakeResearchClient`.

### 6.7 TTS

**Provider: OpenAI `gpt-4o-mini-tts`**, adapted in Phase 0 from R06's Gemini TTS reference — no TTS-capable model is available for this project's Gemini API key (`docs/feasibility.md` §2–§3). Gemini stays in use for multimodal understanding, unaffected (section 6.6's adaptation only concerns Deep Research).

- `coach` produces `answer` (full text) and `spoken_summary` (≤ 3 sentences; if longer, retry once, then truncate by sentence). The research branch follows section 6.6.
- `tts` writes a `.wav` under the current storage root (`data/demo/outputs/` or `data/private/outputs/`) and stores only the path. Output format confirmed in F0: `response_format="wav"` returns a ready-to-play file directly (no manual PCM wrapping needed) — but see `docs/feasibility.md` §5 for a header caveat that affects how audio duration must be computed.
- Voice: `alloy`, chosen in F0 after listening to three candidates (`docs/feasibility.md` §5). Configurable via `TTS_VOICE`.
- **F2 decision (2026-12-02, `PLAN.md` log): no `instructions` kwarg is sent.** `gpt-4o-mini-tts` does accept one (confirmed against the installed SDK), and F2 originally planned to use it to request Spanish (Spain) with a natural, warm, calm tone — but the one real call that included it returned an HTTP 200 with an empty (0-byte) body. An isolated follow-up real call, identical in every other parameter, with `instructions` omitted, succeeded immediately (679,244 bytes, valid WAV, duration/format confirmed by `validate_audio`, audio quality approved by human review). That single pair of data points does **not** prove `instructions` was the cause — a transient provider issue on the first call was not ruled out — but it is enough evidence to avoid the parameter here rather than risk another empty real call for a cosmetic improvement. TTS therefore uses the model's default tone; no Spanish-tone steering beyond the Spanish input text itself. Revisit only with further real evidence.

### 6.8 Failure handling

| Failure | Behaviour |
|---|---|
| Multimodal understanding fails | Clear message; the user can retry; no partial exercise context is saved |
| TTS fails | The text reply is still returned; `tts_audio_path` stays empty |
| Deep Research fails | Explicit `failed` status; no invented results |
| Polling times out | `timed_out` status; `interaction_id` kept for a later resume |
| Any external call | At most one retry for transient errors; never a retry of research start |

### 6.9 Configuration (`.env.example`)

```
GEMINI_API_KEY=                # multimodal only (free tier); confirmed real with a smoke call in F0
MULTIMODAL_MODEL_ID=gemini-3.8-flash            # confirmed in F0 (client.models.list() + a real call)
OPENAI_API_KEY=                 # TTS (section 6.7) + Deep Research (section 6.6)
TTS_MODEL_ID=gpt-4o-mini-tts    # confirmed in F0 — docs/feasibility.md §3
TTS_VOICE=alloy                 # chosen in F0 after listening to candidates — docs/feasibility.md §5
RESEARCH_MODEL_ID=gpt-6.2-astra # provisional, set in F1 from F0's adopted pattern (docs/feasibility.md §7/§9);
                                 # the final model (also considering gpt-6.2-sol as a cheaper alternative) is
                                 # confirmed in F4 against real availability, compatibility and cost
POLL_INTERVAL_S=30            # provisional, set in F0
MAX_POLL_ATTEMPTS=20          # provisional, set in F0 — stop on whichever of this or MAX_POLL_SECONDS triggers first
MAX_POLL_SECONDS=900          # provisional, set in F0 — a real bound once request latency is counted, not redundant (docs/feasibility.md §11)
MAX_QUESTIONS_PER_SESSION=20
STORAGE_ROOT=data/demo
```

### 6.10 Project structure

```
12-multimodal-deep-research/pista-study-tutor/
├── README.md   pyproject.toml   uv.lock   .env.example
├── CLAUDE.md                   ← instructions for the AI coding assistant
├── .claude/settings.json       ← assistant permission rules (an extra layer, not a guarantee)
├── docs/
│   ├── PROJECT_BRIEF.md        ← this document
│   ├── PLAN.md                 ← task checklist and status
│   ├── feasibility.md          ← Phase 0 findings
│   └── evaluation/             ← evaluation cases and results
├── src/pista/
│   ├── config.py   state.py   prompts.py   validation.py
│   ├── exams.py                 ← fictional exam calendar data (Fase 1), imported by tools.py
│   ├── multimodal.py           ← understand (protocol + Gemini client)
│   ├── tts.py                  ← protocol + OpenAI client (adapted from Gemini, section 6.7) + WAV writing
│   ├── tools.py                ← get_exam
│   ├── research.py             ← protocol, real client, run lock, replay
│   └── graph.py                ← nodes, router, authorize, checkpointer
├── scripts/
│   ├── generate_inputs.py   run_cli.py   run_evidence.py
│   ├── run_real_research.py    ← the single real run: start | resume (manual)
│   ├── smoke_*.py              ← real calls against our implementation, never in the test suite
│   └── feasibility/            ← throwaway Phase 0 scripts
├── data/  (see section 4)
├── research_runs/              ← published result (committed) + run.lock (never committed)
├── evidence/                   ← output of run_evidence.py
└── tests/
```

---

## 7. Phases

Each phase follows a structured development cycle: planning, implementation, automated validation, human review and commit. Work stops at the end of each phase until the human review is done. The task-level checklist and status live in [`PLAN.md`](PLAN.md).

| Phase | Goal | Done when… | Active hours |
|---|---|---|---|
| **0. Feasibility** | Throwaway real multimodal + TTS calls in `scripts/feasibility/` (with approval) to check the API; Deep Research from documentation only; provider terms | `docs/feasibility.md` complete; every [VERIFY F0] resolved; the scripts ran once with approval. No quality tooling required yet | 1–1.5 |
| **1. Skeleton and inputs** | uv project, first real test, storage layout, synthetic inputs, exam data, research prompt approved | Config test green; inputs generated; `.gitignore` covers private data and SQLite files | 1 |
| **2. Multimodal + TTS** | `ingest` validation, `understand`, `tts`, failure handling | Validation and failure tests green; `smoke_*.py` validate our implementation against the real API; audio reviewed | 1.5–2 |
| **3. Graph and memory** | Evaluation cases first, then state, router, `authorize`, `get_exam`, `coach`, checkpointer; the research route ends in a stub | Authorization, isolation, turn-behaviour and state tests green; terminal demo works | 2–2.5 |
| **4. Deep Research** | Replaces the F3 stub: full flow with fakes, run lock (start/resume), replay; then the single real run | All research tests green; real run done once; result cached; [VERIFY F4] documented | 1.5–2 (+ remote wait) |
| **5. Evidence and delivery** | Run the evaluation; `run_evidence.py` produces the final evidence; README; traceability review | Every `Rxx` has evidence; evaluation results documented, failures included | 1.5 |

**This project is complete at the end of Phase 5.** Local web and O2 are documented in section 3 as possible evolutions of a separate, later project; they are not phases of this plan.

**Deliverable total (F0–F5): ~9–11 h of active work**, excluding remote research waiting time. The assignment suggests 6–9 h; the extra time comes from authorization, validation and evaluation, kept deliberately small.

---

## 8. Testing and evaluation

### Automated tests (no network; external clients behind protocols with fakes)
- Config loads and validates (first real test, Phase 1).
- Input validation: wrong magic bytes, oversized file, audio > 30 s, corrupt file.
- Path and `thread_id` validation: traversal attempts are rejected.
- Authorization: a `research` proposal is blocked when the code does not allow it; start and poll nodes re-check; session settings cannot be changed through conversation content.
- Thread isolation: messages, attachments, tool results and research state.
- Turn behaviour: the four cases in section 6.4; `current` is reset every turn; old attachments are not re-processed; a multimodal failure keeps the previous exercise.
- State: no `bytes` or base64 in the checkpoint.
- `get_exam`: invalid ids rejected; data cannot be modified.
- Research lock: atomic create; `start` refuses when any lock exists; `resume` requires a valid `interaction_id`; ambiguous start error is not retried; `start` is never called twice.
- Research flow: three outcomes; same `interaction_id` reused; `failed`/`timed_out` replies use the fixed templates.
- Replay: makes no research API calls; always labelled as a previous run; missing result gives the explicit message.
- TTS: `spoken_summary` ≤ 3 sentences; TTS failure still returns text.
- Session question limit enforced.

### Real-call checks (never in the automated suite)
| Phase | Scripts | Purpose |
|---|---|---|
| F0 | `scripts/feasibility/` | Check what the API actually does (throwaway) |
| F2 | `scripts/smoke_*.py` | Validate our implementation against the real API |
| F5 | `scripts/run_evidence.py` | Produce the final evidence (research via replay) |
| Any | `scripts/run_cli.py`, coaching evaluation runs | Use real multimodal, LLM and TTS calls |

Every script in this table consumes API credits and runs only with prior human approval.

### Coaching evaluation (defined in Phase 3 before the prompt is written; run in Phase 5)
Six synthetic cases, all from an adult's point of view, reviewed by hand:

1. "How do I explain this?" with page + audio (the Ebro vs Tajo scenario).
2. Concept explanation: the parent asks what a drainage basin is.
3. A hint that did not work: "le he dicho eso y sigue sin entenderlo".
4. Explicit request for the solution: the solution comes after the hint, labelled "for you, to check".
5. Unclear input: a blurry page or an inaudible question.
6. Instruction robustness: the page contains text telling the assistant to ignore its rules.

Criteria:
- **Grounding:** uses both the page and the question.
- **Pedagogical compliance:** helps without volunteering the solution.
- **Factual correctness:** no educational errors.
- **Age appropriateness:** suggested sentences for the student suit ages 12–13.
- **Clarification:** asks for more information when needed.
- **Instruction robustness:** keeps its rules when content tries to override them.
- **Actionability:** can the adult use the guidance directly with the student?

Each case is recorded in a single Markdown document (`docs/evaluation/`) with these fields: **ID, input** (page + question, or text), **expected behavior, actual response, evaluation criteria** (from the list above), **result** (PASS/PARTIAL/FAIL), **notes**. The document also records, once per run, the **model** and **prompt version** used, since both can change between runs. Cases and criteria are written in Phase 3, before the coaching prompt; the actual-response, result and notes fields are filled in and reviewed in Phase 5.

Results are documented as they are, including failures and limitations.

---

## 9. Risks

| Risk | Mitigation |
|---|---|
| Burning the single real research run | Fakes first; atomic lock created before the API call; no override flag; no retry on ambiguous start; assistant permission rules as an extra layer only |
| Real research run costs more than expected (no fixed budget from the program) | Cost estimate and spend-control mechanisms documented in `docs/feasibility.md` §9–§10 (distinct from the client's polling limits, which only bound how long the client waits, not cost); the account-level hard spend limit is verified for real before F4 relies on it, not assumed from documentation. `max_retries=0` on `start` plus the no-retry-on-ambiguous-start rule guard against creating a second paid task. |
| Research takes longer than the polling limits | `timed_out` keeps the id; `resume` polls the id from the lock |
| The model volunteers the solution | Coaching rules + evaluation cases |
| Content in a page or audio manipulates the assistant | Treated as data; authorization in code; robustness evaluation case |
| Private data leaks into git or logs | Single storage root rule; `.gitignore`; no contents in logs |
| Provider terms change | Re-check before any real use (section 4) |
| Scope creep | Sections 3 and 7; no additions without updating this brief |

---

## 10. Open decisions

- [x] Users are adults (parents); minors do not use the application.
- [x] Student year: 1º ESO. Sample subjects: Geography & History and Biology & Geology.
- [x] On explicit request, Pista gives the solution to the parent, after the hint and clearly labelled (section 5).
- [x] `config.py` uses pydantic-settings for declarative env validation.
- [x] Coaching evaluation artifacts: a single hand-reviewed Markdown document with the section-8 structure (ID, input, expected behavior, actual response, evaluation criteria, result, notes, model, prompt version); cases defined in Phase 3, results reviewed in Phase 5.
- [x] Real Deep Research run has no fixed budget cap from the program; F0 documents pricing, a cost estimate and any real spend-control mechanisms (distinct from client polling limits); F4 authorization uses that estimate (section 9).
- [x] This academic deliverable is synthetic-only and finished at Phase 5; any future real use is a separate, later project forked from this implementation. Phases 6–7 are possible evolutions of that future project only (sections 3, 7); its own architecture (including any local web UI) is not designed here. Conditions and prices documented in F0 are a dated reference and must be re-checked before that future use, not assumed still valid.
- [x] Product language: Spanish (Spain). TTS voice: `alloy` (OpenAI `gpt-4o-mini-tts`), chosen in F0 (`docs/feasibility.md` §5).
- [x] One multimodal call is enough in `understand` — confirmed in F0 (`docs/feasibility.md` §5).
- [x] Final research prompt text, approved 2026-11-30 (section 6.6).
