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

The project is under active development.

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
- Conditional routing between direct responses and tool execution, with
  argument validation and explicit handling of empty search results.

- Automated unit and integration testing with 66 passing tests.

The assistant responds in Spanish.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| LangChain (langchain-openai) | Shared ChatOpenAI integration, native message handling, and tool calling |
| OpenAI Responses API | LLM interaction through ChatOpenAI |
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
├── tools.py       # Read-only educational resource lookup
├── data/
│   └── educational_resources.json
├── samples/
│   ├── fractions.png
│   └── question.wav
├── outputs/
│   └── response.wav
├── tests/
│   ├── conftest.py
│   ├── test_tools.py
│   ├── test_multimodal.py
│   ├── test_graph.py
│   └── test_main.py
├── .env.example
├── pyproject.toml
├── uv.lock
└── README.md
```

## Getting Started

From the project directory, install the dependencies:

```bash
uv sync
```

Copy `.env.example` to `.env` and configure your OpenAI API key.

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

Enter `exit` to end the conversation.

Running the assistant makes real, billed OpenAI API calls.

## Automated Testing

Run the test suite from the project directory:

```bash
uv run pytest -v
```

The suite includes 66 unit and integration tests:

| Test module | Tests | Coverage |
|---|---:|---|
| `test_tools.py` | 9 | Resource lookup, normalization, and argument validation |
| `test_multimodal.py` | 32 | Image processing, audio validation, transcription, and speech generation |
| `test_graph.py` | 14 | Conversation memory, thread isolation, multimodal persistence, and tool routing |
| `test_main.py` | 11 | CLI commands, attachment handling, and audio generation error handling |

External API calls are mocked. Graph integration tests use the real
LangGraph workflow, in-memory checkpointer, and educational resource tool.
The suite uses dummy credentials and runs without a `.env` file or API costs.

## Project Scope and Privacy

Pista is an educational prototype intended for adult users,
not a production application or a tutor directly accessed
by children.

All demonstration inputs will be fictional and will not contain
personal data from minors. The sample audio uses a synthetic voice.

Conversation history is isolated by thread ID, stored in memory,
and lost when the application exits.

Only image and audio file references, extracted image text, and audio
transcriptions are retained in the conversation state, not binary file
data or base64 representations. Subsequent turns rely on the extracted
content and transcriptions rather than the original files.

## Known Limitations

- Educational resource lookup is limited to the curated catalog and exact
  topic matches after normalization.
- Sentence segmentation for spoken text uses a simple punctuation-based
  heuristic; the three-sentence limit is approximate.
- Realtime audio generation has no explicit receive timeout in the current
  implementation. A stalled connection may block the terminal.

## Academic Context

Developed for **Module 12 — Deep Research + Multimodal**,
as part of the AI Engineering Master's program.
