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

The assistant responds in Spanish.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| OpenAI Responses API | LLM interaction |
| GPT-4.1 mini | Response generation and image content extraction |
| LangGraph | Workflow orchestration, state management, and checkpointing |
| python-dotenv | Environment configuration |
| uv | Dependency and environment management |

## Project Structure

```text
pista/
├── main.py        # Application entry point and interactive CLI
├── config.py      # Environment configuration and OpenAI client
├── prompts.py     # Assistant and image extraction prompts
├── multimodal.py  # Image processing and content extraction
├── graph.py       # LangGraph workflow and checkpointing
├── samples/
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

Enter `exit` to end the conversation.

Running the assistant makes real, billed OpenAI API calls.

## Project Scope and Privacy

Pista is an educational prototype intended for adult users,
not a production application or a tutor directly accessed
by children.

All demonstration inputs will be fictional and will not contain
personal data from minors.

Conversation history is isolated by thread ID, stored in memory,
and lost when the application exits.

Only image file references and extracted text are retained in the
conversation state, not binary image data or base64 representations.
Subsequent turns rely on the extracted content rather than the original image.

## Academic Context

Developed for **Module 12 — Deep Research + Multimodal**,
as part of the AI Engineering Master's program.
