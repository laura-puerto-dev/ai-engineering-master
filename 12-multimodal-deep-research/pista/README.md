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

The assistant responds in Spanish.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| OpenAI Responses API | LLM interaction |
| GPT-4.1 mini | Response generation |
| python-dotenv | Environment configuration |
| uv | Dependency and environment management |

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

Enter `exit` to end the conversation.

Running the assistant makes real, billed OpenAI API calls.

## Project Scope and Privacy

Pista is an educational prototype intended for adult users,
not a production application or a tutor directly accessed
by children.

All demonstration inputs will be fictional and will not contain
personal data from minors.

Conversation history is currently stored in memory and is lost
when the application exits.

## Academic Context

Developed for **Module 12 — Deep Research + Multimodal**,
as part of the AI Engineering Master's program.
