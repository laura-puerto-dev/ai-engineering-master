# Pista — Multimodal Educational Assistant

**Multimodal AI, Conversational Memory, Tool Calling, and Deep Research with LangGraph**

An AI-powered educational assistant designed to help parents
explain school concepts to their children through age-appropriate
explanations, analogies, and progressive hints.

## Motivation

Pista originated from a personal need: finding better ways to
explain school concepts to my 12-year-old children when they
struggle to understand them.

Rather than solving exercises directly for children, Pista helps
parents guide them toward understanding and independent learning.

Parents can also request complete, step-by-step solutions when
they need to understand a concept themselves before explaining it.

## Current Status

The academic prototype is complete.

Implemented and manually validated:

- Age-appropriate explanations and analogies.
- Progressive hints without revealing exercise solutions.
- Complete step-by-step solutions when explicitly requested
  by the parent.
- Interactive terminal-based conversation.
- In-memory conversation history across multiple turns.
- LangGraph workflow with in-memory checkpointing (`InMemorySaver`).
- Isolated conversation histories using `thread_id`.
- Switching between conversations without restarting the application.
- Image input with educational content extraction.
- Reuse of extracted image content across conversation turns without
  resending the original image.
- WAV audio input with Spanish transcription and a maximum duration
  of 30 seconds.
- Combined image and audio input in a single conversation turn.
- Reuse of audio transcriptions across conversation turns.
- On-demand WAV audio output from the latest assistant response in the
  active conversation, with text adapted to a maximum of three sentences.
- Graceful handling of audio generation errors without losing conversation history.
- Read-only tool calling to find interactive educational resources in a curated
  catalog of eight PhET simulations.
- Conditional routing between direct responses, tool execution, and deep research,
  with argument validation and explicit handling of empty search results.
- Background research with native web search, bounded polling, and progress messages.
- Resumption of pending research using the same response ID within the active thread.
- Persistence of completed research reports and cited sources as JSON.
- Reuse of completed research in follow-up questions without starting a new task.
- Automated unit and integration testing with 94 passing tests.

The assistant responds in Spanish.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| LangChain (langchain-openai) | Shared ChatOpenAI integration, native message handling, and tool calling |
| OpenAI Responses API | LLM interaction through ChatOpenAI and background research through the OpenAI SDK |
| GPT-6.1 Terra | In-depth research with native web search |
| GPT-6 Luna | Response generation, image content extraction, and spoken text preparation |
| OpenAI Audio Transcriptions API | Speech-to-text |
| gpt-transcribe | Spanish audio transcription |
| OpenAI Realtime API | Speech generation over WebSockets |
| gpt-realtime-2.1-mini | Spanish audio output |
| LangGraph | Workflow orchestration, conditional routing, tool execution, and checkpointing |
| python-dotenv | Environment configuration |
| uv | Dependency and environment management |
| pytest | Automated unit and integration testing |

## Project Structure

```text
pista/
├── main.py        # Application entry point and interactive CLI
├── config.py      # Environment configuration, ChatOpenAI model, and OpenAI client
├── prompts.py     # Assistant, image extraction, and audio preparation prompts
├── multimodal.py  # Image processing, audio transcription, and speech generation
├── graph.py       # LangGraph workflow, tool routing, and checkpointing
├── tools.py       # Educational resource lookup and research request tool
├── research.py    # Background research, bounded polling, and result persistence
├── data/
│   └── educational_resources.json
├── samples/
│   ├── fractions.png
│   └── question.wav
├── outputs/
│   ├── response.wav
│   ├── research.json
│   └── research_integers.json
├── tests/
│   ├── conftest.py
│   ├── test_tools.py
│   ├── test_multimodal.py
│   ├── test_graph.py
│   ├── test_main.py
│   └── test_research.py
├── .env.example
├── pyproject.toml
├── uv.lock
├── EVIDENCE.md
└── README.md
```

## Getting Started

From the project directory, install the dependencies:

```bash
uv sync
```

Copy `.env.example` to `.env` and configure your OpenAI API key.
The model settings are:

```dotenv
MULTIMODAL_MODEL_ID=gpt-6-luna
STT_MODEL_ID=gpt-transcribe
TTS_MODEL_ID=gpt-realtime-2.1-mini
DEEP_RESEARCH_MODEL_ID=gpt-6.1-terra
```

Keep `.env` private and never commit API credentials.

Run the assistant:

```bash
uv run python main.py
```

Use `/thread <id>` to create or switch between conversations.
For example, `/thread pista-002` switches to a separate conversation
with its own history.

Use `/image <path>` to attach an image to the next question.
For example, `/image samples/fractions.png` attaches a sample exercise.
Then enter a question about the image.

Use `/audio <path>` to attach a WAV audio file to the next question.
For example, `/audio samples/question.wav` attaches a synthetic spoken question.
Audio files must be non-empty and no longer than 30 seconds.
Use both `/image` and `/audio` before entering a question to combine
image and audio content in the same turn.

Use `/tts` to generate a short spoken version of the latest assistant
response in the active conversation. The full written response remains
unchanged. The generated WAV file is saved to `outputs/response.wav`,
overwriting the previous audio. A sample output is included as evidence.

Ask for interactive educational resources in natural language, for example:
`¿Puedes recomendarme una simulación interactiva sobre fracciones?`
Pista searches the local catalog and recommends matching resources with links.
If no resources match, it reports that no matching resources are available.
The lookup itself does not make external API calls.

Request deep research explicitly in natural language, for example:
`Realiza una investigación en profundidad sobre recursos gratuitos de Matemáticas para 1.º de ESO e incluye las fuentes consultadas.`
Use `/research-status` to check a pending investigation in the current thread
or display its completed report.

Enter `exit` to end the conversation.

Running the assistant makes real, billed OpenAI API calls.

## Deep Research

The LangGraph workflow routes ordinary questions to a direct response,
resource requests to the read-only catalog tool, and explicit research
requests to separate research nodes:

```mermaid
flowchart TD
    Start([START]) -->|New message| Chat[Chat]
    Start -->|Research status| Poll[Poll research]
    Chat -->|Direct response| End([END])
    Chat -->|Catalog lookup| Tools[Tools]
    Tools --> Chat
    Chat -->|Research request| Research[Start research]
    Research -->|ID checkpointed| Poll
    Research -->|Start failed| End
    Poll --> End
```

The research node starts a remote task with `background=True` and `store=True`.
The response ID is checkpointed before polling begins. Pending tasks can be
queried again using `/research-status` without creating another investigation.
The workflow handles completion, unsuccessful terminal states, API errors,
and exhausted polling windows.

| Limit | Value |
|---|---:|
| Maximum output tokens | 8,000 |
| Maximum research tool calls | 10 |
| Maximum polling attempts per window | 30 |
| Polling time budget per window | 120 seconds |
| Polling interval | 4 seconds |

Progress messages are displayed during polling. Exhausting the local polling
budget does not cancel the remote task. These limits help control consumption
but do not guarantee a fixed monetary cost or a strict wall-clock deadline.

Completed reports and cited sources are saved to `outputs/research.json`,
overwriting the previous report. The completed report also remains in the
active conversation history for follow-up questions.

### Previous research results

Two real research executions are included as evidence:

- [Christmas mathematics study plan](outputs/research.json): completed after
  resuming polling with `/research-status`.
- [Integer learning resources](outputs/research_integers.json): completed within
  the initial polling window; the report was preserved separately.

To inspect a previous execution without API calls, run from the project directory:

```bash
uv run python -m json.tool --no-ensure-ascii outputs/research.json
```

This displays a saved report from an earlier execution, not a new investigation.
The JSON files contain the research query, response ID, status, report, and
structured cited sources. The report may contain additional links beyond the
structured citation annotations.

## Automated Testing

Run the test suite from the project directory:

```bash
uv run pytest -v
```

The suite includes 94 unit and integration tests:

| Test module | Tests | Coverage |
|---|---:|---|
| `test_tools.py` | 9 | Resource lookup, normalization, and argument validation |
| `test_multimodal.py` | 32 | Image processing, audio validation, transcription, and speech generation |
| `test_graph.py` | 24 | Conversation memory, thread isolation, multimodal persistence, tool routing, and research lifecycle |
| `test_main.py` | 11 | CLI commands, attachment handling, and audio generation error handling |
| `test_research.py` | 18 | Background task creation, polling limits, timeout recovery, resumption, and source extraction |

External API calls are mocked. Graph integration tests use the real
LangGraph workflow, in-memory checkpointer, and educational resource tool.
The suite uses dummy credentials and runs without a `.env` file or API costs.

## Execution Evidence

See [EVIDENCE.md](EVIDENCE.md) for representative real execution excerpts,
multimodal inputs, audio output, conversation isolation, catalog lookup,
research results, and automated test results. Research failure scenarios are
covered by controlled tests rather than additional paid investigations.

## Project Scope and Privacy

Pista is an educational prototype intended for adult users,
not a production application or a tutor directly accessed
by children.

All demonstration inputs are fictional and do not contain
personal data from minors. The sample audio uses a synthetic voice.

Conversation history is isolated by thread ID, stored in memory,
and lost when the application exits. Pending research IDs are also lost
locally on exit; completed JSON reports remain on disk. Background research
uses provider-side response storage and external web search.

Only image and audio file references, extracted image text, and audio
transcriptions are retained in the conversation state, not binary file
data or base64 representations. Subsequent turns rely on the extracted
content and transcriptions rather than the original files.

## Known Limitations

- Educational resource lookup is limited to the curated catalog and exact
  topic matches after normalization.
- Sentence segmentation for spoken text uses a simple punctuation-based
  heuristic; the three-sentence limit is approximate. Generative speech
  output is not guaranteed to reproduce the prepared text verbatim.
- Realtime audio generation has no explicit receive timeout in the current
  implementation. A stalled connection may block the terminal.
- Research polling blocks the CLI during each bounded polling window.
- Only the latest research task is tracked per thread, and the default JSON
  output is overwritten by subsequent completed investigations.
- Saved reports can be inspected offline but are not automatically loaded
  into new conversation threads.

## Academic Context

Developed for **Module 12 — Deep Research + Multimodal**,
as part of the AI Engineering Master's program.

The assignment's Gemini-based reference implementation was adapted to OpenAI,
in line with the instructor's flexibility regarding technology choices.
GPT-6 Luna and gpt-transcribe replace the reference multimodal model,
and gpt-realtime-2.1-mini provides speech output. Background research uses
GPT-6.1 Terra with native web search through the Responses API rather than
Gemini Deep Research through the Interactions API. Accordingly,
`DEEP_RESEARCH_MODEL_ID` and the response ID replace the reference agent
configuration and interaction ID.

Two real research executions were performed: the first to validate the
research lifecycle and resumption, and the second to validate progress
feedback and completion within the initial polling window. Both reports
are retained to avoid further research calls during demonstrations.
