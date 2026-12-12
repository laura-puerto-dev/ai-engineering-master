# AI Engineering Master

Hands-on exercises and projects from my AI Engineering Master's program, covering the end-to-end lifecycle of production AI systems.

This repository documents my practical work throughout the program, from model selection and prompt engineering to AI application architecture, orchestration, RAG, observability, evaluation, and production deployment.

## Projects

| Project | Topic | Key concepts |
|---|---|---|
| [01 - Model Selection](./01-model-selection/) | LLM selection for an e-commerce assistant | Model requirements, trade-offs, evaluation, latency and cost |
| [02 - Prompt Engineering with OpenAI](./02-prompt-engineering-openai/) | Prompt design and iterative evaluation for an e-commerce assistant | Structured prompting, few-shot, guardrails, prompt injection, evaluation |
| [03 - Conversational Systems Architecture](./03-conversational-systems-architecture/) | Architecture design for an AI product recommendation assistant | Functional and non-functional requirements, layered architecture, separation of concerns, ReAct |
| [04 - LangChain Fundamentals](./04-langchain/) | LCEL pipelines and conversational tool calling with a local LLM | LCEL, Ollama, tool calling, conversational memory, external data retrieval |
| [05 - LangGraph Fundamentals](./05-langgraph/) | Stateful workflows and conversational agents with a local LLM | State management, conditional routing, retry loops, error handling, tool calling, conversation memory, human-in-the-loop authorization, checkpointing |
| [06 - Langfuse & LangSmith](./06-langfuse-langsmith/) | LLM observability and evaluation for a LangGraph workflow | End-to-end tracing, Langfuse, LangSmith, token usage, latency analysis, retry inspection |
| [07 - Open Models](./07-open-models/) | LoRA fine-tuning of Qwen3-0.6B for a support ticket classifier | Supervised fine-tuning, LoRA adapters, prompting vs. few-shot vs. fine-tuning, frozen train/val/test protocol, Hugging Face Hub publishing |
| [08 - Closed Models](./08-closed-models/) | Gemini fine-tuning on Vertex AI vs. Claude, compared against S7's open models | Closed-model supervised tuning, tuned-model endpoints, cross-provider evaluation, cost/quality/control trade-offs |
| [09 - Databases for AI Agents](./09-databases/municipal-field-operations/) | Secure semantic and geospatial search for municipal incidents | PostgreSQL, pgvector, PostGIS, multilingual embeddings, semantic similarity, geographic filtering, Row-Level Security (RLS), department isolation |
| [10-11 - RAG & CRAG](./10-11-rag-crag/policy-consultant/) | Citable, access-controlled RAG for an HR policy assistant, evolving toward Corrective RAG (CRAG) | PostgreSQL, pgvector, Row-Level Security, local BGE-M3 embeddings, incremental corpus sync, structured-output generation, index-resolved citations, abstention |
| [12 - Multimodal & Deep Research](./12-multimodal-deep-research/pista/) | Pista — Multimodal educational assistant for parents with deep research capabilities | LangGraph, multimodal input, speech-to-text, text-to-speech, isolated conversational memory, validated tool calling, background research, bounded polling, automated testing |
| [13 - Fine-tuning with LoRA](./13-fine-tuning-lora/erp-incident-assistant/) | ERP Incident Assistant — Behavioral adaptation of a small language model using QLoRA | QLoRA, PEFT, 4-bit NF4 quantization, supervised fine-tuning, prompt token masking, format compliance evaluation, qualitative analysis |


## Repository Structure

Each project is organized in its own numbered directory and includes its own documentation and deliverables.

Additional projects will be added as I progress through the program.
