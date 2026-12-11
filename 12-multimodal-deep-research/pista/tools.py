import json
from pathlib import Path

from langchain_core.tools import tool

CATALOG_PATH = Path(__file__).parent / "data" / "educational_resources.json"

VALID_SUBJECTS = {"mathematics", "physics and chemistry"}


@tool
def find_educational_resource(
    subject: str,
    topic: str,
) -> list[dict]:
    """Find interactive educational resources in the curated catalog.

    Args:
        subject: Subject in English: mathematics or physics and chemistry.
        topic: Educational topic in English, such as fractions,
            equivalent fractions, integers, area, density, or forces.
    """
    subject = subject.strip().lower()
    topic = topic.strip().lower()

    if subject not in VALID_SUBJECTS:
        raise ValueError(f"Unsupported subject: {subject}")

    if not topic:
        raise ValueError("Topic cannot be empty.")

    with CATALOG_PATH.open(encoding="utf-8") as file:
        resources = json.load(file)

    return [
        resource
        for resource in resources
        if resource["subject"] == subject and topic in resource["topics"]
    ]
