# Phase 0 — Feasibility findings

> Resolves every `[VERIFY F0]` item in `PROJECT_BRIEF.md` and closes the open decisions in its section 10 that belong to this phase. Dated 2026-11-29. Findings come from public documentation and from real smoke calls against Gemini's free tier and OpenAI's existing billed tier — no Deep Research task was started in this phase (Gemini's or OpenAI's).
>
> Each finding is labeled by source: **documented** (public docs, not independently verified against a real account), **confirmed** (a real call or a real `models.list()` against this project's own accounts), or **pending** (needs the single real run or a human check). Model/provider IDs stay configurable via env vars so they can be corrected if any documented claim turns out to be wrong — which happened twice in this phase (section 3).

---

## 1. Provider terms re-check (Gemini API, dated 2026-11-29)

Source: https://ai.google.dev/gemini-api/terms (redirects to https://aistudio.google.com/docs/terms), effective date stated as 2026-03-23.

- Users must be 18+; API Clients may not be directed at or likely accessed by under-18s. Confirmed, unchanged from the brief's original note.
- **Free tier ("Unpaid Services"):** inputs/outputs may be used to improve Google's products and may be read by human reviewers (account/key de-identified first).
- **Paid tier:** prompts/responses not used to improve products; processed under a data processing agreement.
- **Two distinct EEA/Switzerland/UK clauses — read literally, not paraphrased:**
    1. **Data-handling clause**, triggered by the *developer's own location*: *"If you're in the European Economic Area, Switzerland, or the United Kingdom, the terms under 'How Google uses Your Data' in 'Paid Services' apply to all Services..."* — i.e. if the developer is physically in the EEA/CH/UK, Google applies the paid-tier data-handling terms to **all** calls, free or paid, regardless of whether any third party is involved.
    2. **"Paid Services only" clause**, triggered by *making an API Client available to users* in those regions: *"You may use only Paid Services when making API Clients available to users in the European Economic Area, Switzerland, or the United Kingdom."* An "API Client" is defined elsewhere in the same document (the minors clause) as *"a website, application, or other service."*
    - Reasoned, non-definitive conclusion: a local script/notebook run only by the developer herself, never published or distributed to any third party, fits poorly with "making API Clients available to **users**" read strictly — that phrase targets distributing a product to others, not calling the API for oneself. The text does not, however, explicitly exclude a sole developer acting as her own "user," and Google has not clarified this exact scenario publicly (checked the official developer forum thread on this clause; a Google team member only restated the clause without addressing the solo-developer case). **Treated here as a reasoned judgment call, not a legal certainty, dated today.**
    - Practical effect for this project: clause 1 applies regardless (the developer is in Spain) — free-tier content is still subject to Google's Paid-Services-style data handling, which is a *privacy* improvement, not a restriction. Clause 2 is the one judged, reasonedly, not to apply to this solo local use — this is the basis for keeping Gemini's free tier for multimodal.
- Any future real (non-synthetic, deployed) use must re-check this page again, not assume today's reading still holds — both because terms can change and because Google has not settled the solo-developer ambiguity.

## 2. Tier decision — multimodal and TTS

**Multimodal: Gemini free tier, no billing activated.** Confirmed working with a real call (section 5). Rationale: 100% synthetic data, no personal data, zero cost, the reasoned EEA reading above, and the project's explicit rule to never activate Gemini billing.

**TTS: adapted to OpenAI (`gpt-4o-mini-tts`), not Gemini.** Gemini's free-tier key exposes no TTS-capable model at all (section 3) — this was discovered empirically, not from documentation, by actually calling the API and then listing the account's real models. Since the no-Gemini-billing rule rules out paying to unlock a hypothetical paid-tier TTS model, and the OpenAI account already in billed use (for Deep Research, section 8) covers TTS at no new activation step, R06/R07 are adapted the same way as R12: same capability demonstrated, different provider, documented here rather than silently.

## 3. Model IDs confirmed — against the real API, not just documentation

- **`gemini-3.8-flash`** — multimodal (text/image/audio), free tier. **Confirmed two ways**: it appears in `client.models.list()` for this project's free-tier key (28 models total, `generateContent` supported), and a real smoke call (`scripts/feasibility/smoke_multimodal.py`) succeeded against it (section 5).
- **`gemini-3.8-flash-lite-tts` is not available for this project's Gemini API key.** The documentation research that produced this name (and `gemini-3.8-flash-tts`) could not be confirmed: querying this account's real model list returned **zero** TTS/speech/audio-capable models out of 28 total. This was caught by actually calling the API (it returned `400 INVALID_ARGUMENT: Unknown name "speechConfig"`), not by trusting the prior research. This is scoped to this account/key — it is not a claim that the model doesn't exist anywhere (e.g. a different tier or region could expose it). Lesson for this phase: **verify model names against a live `models.list()` call before writing any code against them, don't rely on documentation research alone.**
- **TTS adapted to OpenAI**: `gpt-4o-mini-tts`, confirmed both in `client.models.list()` (OpenAI, 103 models total, includes `gpt-4o-mini-tts`, `gpt-audio`, legacy `tts-1`/`tts-1-hd`) and by a real smoke call (section 5) that produced valid, playable WAV files.
- Kept configurable via `MULTIMODAL_MODEL_ID` / `TTS_MODEL_ID` env vars.

## 4. Multimodal input limits

- Real API ceiling: up to ~8.4h of audio / 1M tokens for `gemini-3.8-flash`; inline request (prompt + files) capped at 20 MB total; Files API recommended above that.
- **This project's limits are deliberately stricter, as product policy, not a technical ceiling**: image ≤ 10 MB, audio ≤ 30 s and ≤ 5 MB (brief, section 6.3) — unaffected by the above, since the real API supports far more.

## 5. Real smoke call results

**TTS (`scripts/feasibility/smoke_tts.py`, OpenAI `gpt-4o-mini-tts`):** ran successfully. `response_format="wav"` returns a ready-to-play WAV file directly (no manual PCM-to-WAV wrapping needed, unlike what the Gemini documentation research had assumed). Three candidate voices synthesized (`alloy`, `nova`, `shimmer`) plus the demo parent question, all in `scripts/feasibility/output/`.
- **Checked locally with Python's `wave` module**: all four files are PCM 16-bit, 24 kHz, mono — confirms the documented format. **Caveat found**: the RIFF header's data-size field is the streaming placeholder `0xFFFFFFFF`, so `wave.getnframes()` reports a nonsensical duration directly; real duration had to be estimated from file size instead (`(size - 44) / (sample_rate * sample_width * channels)`). That 44-byte offset is a standard canonical-WAV header size that happened to match these specific files when spot-checked — it is **not** a general solution, since a WAV header can legitimately carry extra chunks before the audio data. **Note for Phase 2's `validation.py`:** compute duration from the actual audio data (e.g. via the `data` subchunk's real size/offset, or by decoding), not by assuming a fixed 44-byte header.
- Durations estimated this way: `demo-question.wav` ≈ 9.9 s (well within the ≤ 30 s limit), `voice-alloy.wav` ≈ 6.75 s, `voice-nova.wav` ≈ 5.55 s, `voice-shimmer.wav` ≈ 6.65 s.
- **Voice decision: `alloy`** — 👤 chosen after listening to the three candidates.

**Multimodal (`scripts/feasibility/smoke_multimodal.py`, Gemini `gemini-3.8-flash`):** ran successfully with a single call combining the synthetic page image and the demo question audio (synthesized by the TTS script above). The response correctly identified the page's exercise (matching Ebro/Tajo/Guadalquivir/Miño to their drainage basins) **and** the audio's specific Ebro-vs-Tajo doubt, explicitly confirming it used both sources, and gave a coaching-style explanation (relief/watershed guidance) without stating the exercise's answer outright. **This closes the brief's open decision (section 10): one multimodal call is enough for `understand`** — no second call needed to combine page and question grounding.

## 6. Deep Research — Gemini Interactions API (as originally specified by R12)

Kept here as reference, even though not adopted (section 8):

- SDK: `client.interactions.create(agent="deep-research-preview-04-2026", input=..., background=True)`; `background=True` is documented as required for async execution; `store=True` is the default and required for background + follow-up via `previous_interaction_id`.
- Polling: `client.interactions.get(interaction.id)`.
- Documented states: `in_progress`, `completed`, `failed`, `cancelled`.
- Result: `interaction.steps[-1].content[0].text`, described as "detailed, cited reports"; exact citation schema not confirmed from the pages fetched.
- Gaps: no explicit cancellation endpoint found in documentation (the `cancelled` state exists, but no `client.interactions.cancel()` was documented in what could be fetched); no explicit budget/quota-cap parameter found.
- Source: https://aistudio.google.com/docs/deep-research, https://aistudio.google.com/docs/interactions.

## 7. Deep Research — OpenAI Responses API (adopted pattern)

- **The dedicated "Deep Research" models (`o3-deep-research`, `o4-mini-deep-research`) were retired on 2026-07-23.** Today's equivalent is a pattern built on the Responses API: a general reasoning model (current guide example: `gpt-6.2-astra`) + the `web_search` tool + `reasoning.effort: "high"`/`"xhigh"` + `background: true`. Source: https://developers.openai.com/api/docs/deprecations, https://developers.openai.com/api/docs/models/o3-deep-research, https://developers.openai.com/api/docs/guides/tools-web-search?api-mode=responses#run-longer-web-research.
- **Start:** `client.responses.create(model=..., input=..., background=true)` → returns immediately with a response `id`.
- **Poll:** `client.responses.retrieve(id)`. Documented states: `queued`, `in_progress`, `completed`, `failed`, `cancelled`, `incomplete`. No state means "client gave up waiting but the remote task is still alive" — that is simply client behaviour: stop polling, persist the `id`, call `retrieve(id)` again later. `incomplete` is a different, server-side state (output truncated, typically `incomplete_details.reason == "max_output_tokens"`), not a resumable timeout.
- **Cancel:** `client.responses.cancel(id)` exists and is idempotent. Source: https://developers.openai.com/api/docs/guides/background.
- **Result + citations — type-based extraction, not fixed positions.** Do not assume `response.output[-1].content[0].annotations`. Instead: iterate `response.output`, select items by their `type` (the assistant's message item, not e.g. `web_search_call`/`reasoning` items), then within that item's `content` select parts with `type == "output_text"`, then within `annotations` filter for `type == "url_citation"` (fields: `url`, `title`, `start_index`/`end_index`). **Before implementing in Phase 4, confirm the full `output` item-type schema against the API reference** (the cookbook example is archived and may not reflect the current schema exactly).
- Source for the output shape: https://developers.openai.com/cookbook/examples/deep_research_api/introduction_to_deep_research_api (archived, pattern still cited as valid in the current web-search guide), https://developers.openai.com/api/docs/guides/tools-web-search?api-mode=responses#run-longer-web-research.
- No "verified organization" requirement found documented for the current models (`gpt-5.6-sol`, `gpt-6.2-astra`) or for background mode / `web_search` — unlike the retired `o3`/`o4-mini` deep research models, which community threads (not official) suggest did require it. Recommend confirming in the account's own dashboard before relying on this, but no extra activation step is expected.

## 8. Decision: Deep Research provider — **OpenAI Responses API (decided)**

- 👤 AI Studio billing panel checked: result **not determinable** — neither the panel nor public documentation confirmed whether Gemini's Deep Research agent is reachable on the free tier.
- Per the project's rule to never activate Gemini billing, the decision tree (see `PLAN.md`) defaults to OpenAI.
- **This is documented as a justified technical adaptation of R12, not an unmet requirement**: the instructor stated in class that the assignment is an approximation open to adaptation; this practice is not mandatory and the program provides no API budget, so all cost is personal; the OpenAI account already in billed use covers this pattern at no new activation cost. The same architectural concepts (background start, persisted id, bounded resumable polling, three+ terminal outcomes, single real run under a lock) are demonstrated, against a different provider than R12 names literally.
- `PROJECT_BRIEF.md` (§2 R12, §6.6, §6.9 env vars, §9 risks) and `PLAN.md` (Phase 0 and Phase 4 bullets) updated accordingly in this same change.

## 9. Cost estimate for one real run

- **Gemini Deep Research** (not used, kept for reference): no official flat per-task price. Unofficial third-party estimates: ~$1–3 for the standard agent, ~$3–7 for the "max" variant, composed of grounding-search queries ($14/1000 beyond the shared 5,000/month free quota) + underlying model tokens. **Not an official Google figure.**
- **OpenAI Responses API pattern (adopted):** also no flat per-task price. Cost = (`web_search` calls × $10/1000) + reasoning/input/output tokens of the chosen model at its published rate. Current pricing (https://developers.openai.com/api/docs/pricing): `gpt-6.2-astra` input $8.00/1M, output $40.00/1M, cached input $0.40/1M. With `reasoning.effort: xhigh` and dozens of search calls, a single research task could plausibly land in a similar $1–10 range, but this is an estimate, not a guarantee — **[VERIFY F4]** the real figure.

## 10. Spend-control mechanisms — preventive caps, not just `cancel()`

`cancel(id)` (section 7) only stops a task already running; it is **not** a pre-emptive spend cap. The real preventive mechanisms found for OpenAI's Responses API:

| Mechanism | Exists? | Preventive (before spend happens)? | Reliability per docs |
|---|---|---|---|
| `max_output_tokens` | Yes | Yes, per call — caps visible + reasoning tokens; triggers `incomplete`/`incomplete_details.reason == "max_output_tokens"` when hit | Documented, mechanical |
| `max_tool_calls` | Yes (confirmed in SDK/API reference) | Yes, per task — caps `web_search` call count | Documented as a cost/latency control, but an unresolved community report (not confirmed or denied by OpenAI) claims it was ignored on the retired `*-deep-research` models, producing 100+ search calls despite the cap. **[VERIFY F4]**: confirm it is actually respected with the pattern this project uses. |
| `reasoning.effort` | Yes | No — it is a qualitative quality/speed dial, not a numeric ceiling | No published per-level token cap; combine with `max_output_tokens` for an actual limit |
| Hard spend limit (org or project, `platform.openai.com` → Limits) | Documented; **not yet verified against this account** | Yes, account-level, monthly, if it works as documented | Docs describe explicitly enabling "Enforce a hard limit" (a plain "spend alert" only notifies, traffic continues); once hit, returns HTTP 429 `organization_spend_limit_exceeded` / `project_spend_limit_exceeded`. **[VERIFY F4]**: confirm this actually exists and behaves this way in practice before relying on it as the primary safety net — see section 12. |
| Rate limits (RPM/TPM/RPD/TPD) | Yes | Indirectly | Documented as fair-access/throughput control, not a budgeting tool — still caps $ spent per minute/day as a side effect |

- Gemini's Interactions API, by contrast, exposed no documented spend-control mechanism beyond general rate limits (section 6) — another point in favor of OpenAI for the F4 authorization decision, independent of the free-tier ambiguity.
- **Recommendation for F4 authorization:** verify the account-level hard spend limit directly (the documentation describes the most unambiguous mechanism, but it hasn't been checked against this account) before relying on it as the safety net, and treat `max_output_tokens` + `max_tool_calls` as best-effort request-level caps, re-verifying `max_tool_calls` is actually honoured before trusting it alone.

## 11. Provisional polling values

```
POLL_INTERVAL_S=30
MAX_POLL_ATTEMPTS=20
MAX_POLL_SECONDS=900
```

The code stops on whichever limit — attempts or elapsed seconds — is reached first, never summed or averaged. Request latency adds to each poll, so elapsed time grows faster than `POLL_INTERVAL_S` alone suggests; which of the two limits ends up binding in practice depends on that latency. Both are kept as real, independent safety bounds.

## 12. `[VERIFY F4]` — only confirmable by the single real run or an account-level check

- Real duration and real cost of one OpenAI Responses API research task with this project's prompt and settings.
- Real shape of `response.output` (item types present, annotation schema) against the type-based extraction design in section 7.
- Whether `max_tool_calls` is actually honoured for this usage pattern (flagged as unreliable per an unresolved community report).
- Whether the account-level hard spend limit (section 10) actually exists and behaves as documented — a dashboard check, not a real research call; do before relying on it.
- Disable the OpenAI SDK's own automatic retries for the `start` call (`max_retries=0`) — the run lock alone does not stop the SDK from retrying internally on transient errors.
- Whether `cancel(id)` behaves as documented in practice. **Not exercised against the real run** to avoid wasting it; `FakeResearchClient` tests verify how *our code* reacts to a cancelled/failed/timed-out state, not the real provider's actual behaviour — the fakes are a contract test for our side, not evidence about OpenAI's.

---

## Open decisions from the brief closed or updated by this phase

- [x] Deep Research provider: OpenAI Responses API (this document, section 8).
- [x] TTS provider: OpenAI `gpt-4o-mini-tts`, not Gemini — no TTS model available for this account's Gemini API key (section 3).
- [x] One vs two multimodal calls in `understand`: **one call is enough** — confirmed by a real smoke call grounding on both image and audio at once (section 5).
- [x] TTS voice: **`alloy`** (section 5).
