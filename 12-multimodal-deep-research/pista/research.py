import json
import os
import time
from pathlib import Path

from config import client
from openai import APITimeoutError
from openai.types.responses import Response

MAX_RESEARCH_OUTPUT_TOKENS = 8_000
MAX_RESEARCH_TOOL_CALLS = 10
MAX_POLL_ATTEMPTS = 30
MAX_POLL_SECONDS = 120.0
POLL_INTERVAL_SECONDS = 4.0


def start_research(query: str) -> str:
    """Start a background research task and return its response ID."""
    query = query.strip()

    if not query:
        raise ValueError("Research query cannot be empty.")

    print("Iniciando investigación en profundidad...", flush=True)

    response = client.with_options(max_retries=0, timeout=30.0).responses.create(
        model=os.environ["DEEP_RESEARCH_MODEL_ID"],
        input=query,
        tools=[{"type": "web_search"}],
        reasoning={"effort": "high"},
        background=True,
        store=True,
        max_output_tokens=MAX_RESEARCH_OUTPUT_TOKENS,
        max_tool_calls=MAX_RESEARCH_TOOL_CALLS,
    )

    print("Investigación iniciada correctamente.", flush=True)

    return response.id


def get_research(response_id: str, timeout: float = 10.0) -> Response:
    """Retrieve an existing background research response."""
    return client.with_options(
        max_retries=0,
        timeout=timeout,
    ).responses.retrieve(response_id)


def poll_research(response_id: str) -> Response | None:
    """Poll an existing research task within the configured limits."""
    print("Consultando el estado de la investigación...", flush=True)

    deadline = time.monotonic() + MAX_POLL_SECONDS

    for attempt in range(MAX_POLL_ATTEMPTS):
        remaining = deadline - time.monotonic()

        if remaining <= 0:
            return None

        try:
            response = get_research(
                response_id,
                timeout=min(10.0, remaining),
            )
        except APITimeoutError:
            pass
        else:
            if response.status not in ("queued", "in_progress"):
                return response

            if (attempt + 1) % 5 == 0:
                print("La investigación sigue en curso...", flush=True)

        if attempt + 1 < MAX_POLL_ATTEMPTS:
            remaining = deadline - time.monotonic()

            if remaining <= 0:
                return None

            time.sleep(min(POLL_INTERVAL_SECONDS, remaining))

    return None


def extract_research_sources(
    response: Response,
) -> list[dict[str, str]]:
    """Extract unique cited web sources from a research response."""
    sources: dict[str, dict[str, str]] = {}

    for item in response.output:
        if item.type != "message":
            continue

        for content in item.content:
            if content.type != "output_text":
                continue

            for annotation in content.annotations:
                if annotation.type == "url_citation":
                    sources[annotation.url] = {
                        "title": annotation.title,
                        "url": annotation.url,
                    }

    return list(sources.values())


def save_research_result(
    response_id: str,
    query: str,
    result: str,
    sources: list[dict[str, str]],
) -> None:
    """Save a completed research report and its cited sources."""
    output_path = Path("outputs/research.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    research_data = {
        "research_id": response_id,
        "query": query,
        "status": "completed",
        "result": result,
        "sources": sources,
    }

    output_path.write_text(
        json.dumps(research_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
