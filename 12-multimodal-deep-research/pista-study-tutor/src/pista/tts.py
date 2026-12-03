"""OpenAI TTS (`tts`, R06) and the spoken_summary sentence-limit rule.

OpenAITTSClient is adapted from Gemini per the brief (section 6.7) --
no TTS-capable model exists for this project's Gemini key
(feasibility.md section 2-3). `openai` is imported lazily inside
`__init__`, never at module level, for the same testability reason as
`multimodal.GeminiUnderstander`: tests inject a fake SDK via
`sys.modules` before constructing the real client.

No custom exception type for TTS, unlike multimodal.UnderstandingError
-- there is no "response can't be trusted" case analogous to
structured-output validation: audio.speech.create() either produces
bytes or the SDK raises its own error. Wrapping that in an empty
exception class would be ceremony with no behaviour attached. Real SDK
errors propagate unmodified so a future `tts` graph node (Phase 3) can
catch them broadly and still return the text answer (brief section
6.8), and `max_retries=0` keeps the SDK from retrying on its own, the
same reasoning as GeminiUnderstander's retry_options and the Deep
Research client's documented `max_retries=0`.

No `instructions` kwarg is sent, by decision (brief section 6.7,
PLAN.md log 2026-12-02): the real call that included it returned an
HTTP 200 with an empty (0-byte) body; an isolated follow-up call with
every other parameter identical except `instructions` omitted
succeeded immediately. That single pair of data points does not prove
`instructions` was the cause (a transient provider issue was not
ruled out), but it is enough evidence to avoid the parameter here
rather than risk another empty real call. TTS uses the model's
default tone -- no Spanish-tone steering beyond the Spanish input text
itself.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

# Splits on whitespace immediately after a terminal punctuation
# character (lookbehind keeps the punctuation attached to the sentence
# it closes), on one or more bare line breaks with no punctuation at
# all, or -- with no whitespace required -- right between a terminal
# punctuation character and an immediately following opening Spanish
# mark (¿/¡), e.g. "¿Lo ves?¡Inténtalo!". Never on whether the next
# sentence happens to start with an uppercase letter, which silently
# fails to split two consecutive lowercase-starting sentences. A run of
# punctuation (e.g. "?!", "...") still yields a single boundary, since
# only the character immediately before the whitespace needs to match.
# Known limitation: an abbreviation followed by another word (e.g.
# "Sr. García") can still be mis-split -- accepted because this is a
# policy guardrail for short, LLM-generated coaching prose, not a
# linguistic tokenizer, and the brief excludes NLP dependencies.
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+|\n+|(?<=[.!?])(?=[¿¡])")


class Speaker(Protocol):
    def synthesize(self, *, text: str, out_path: Path) -> Path: ...


class OpenAITTSClient:
    def __init__(self, *, api_key: str, model: str, voice: str) -> None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ImportError(
                "openai is required for TTS. It is a core project dependency -- "
                "run `uv sync`."
            ) from exc

        self._client = OpenAI(api_key=api_key, max_retries=0)
        self._model = model
        self._voice = voice

    def synthesize(self, *, text: str, out_path: Path) -> Path:
        if not text.strip():
            raise ValueError("synthesize() requires non-empty text")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        response = self._client.audio.speech.create(
            model=self._model,
            voice=self._voice,
            input=text,
            response_format="wav",
        )
        response.write_to_file(out_path)
        return out_path


def split_sentences(text: str) -> list[str]:
    stripped = text.strip()
    if not stripped:
        return []
    return [part.strip() for part in _SENTENCE_BOUNDARY.split(stripped) if part.strip()]


def count_sentences(text: str) -> int:
    return len(split_sentences(text))


def truncate_to_sentences(text: str, max_sentences: int) -> str:
    return " ".join(split_sentences(text)[:max_sentences])


def ensure_sentence_limit(
    text: str,
    *,
    max_sentences: int = 3,
    regenerate: Callable[[], str] | None = None,
) -> str:
    """If `text` already fits, return it unchanged. Otherwise call
    `regenerate` at most once and use its result if it fits; if it
    still doesn't, truncate *that* result (never the original text) --
    brief section 6.7's "retry once, then truncate by sentence" read as
    a sequential pipeline on the current candidate. If `regenerate`
    comes back empty or whitespace-only, that is not a usable
    candidate at all -- fall back to truncating the original `text`
    instead of returning or truncating nothing.
    """
    if count_sentences(text) <= max_sentences:
        return text
    if regenerate is not None:
        candidate = regenerate()
        if candidate.strip():
            if count_sentences(candidate) <= max_sentences:
                return candidate
            return truncate_to_sentences(candidate, max_sentences)
    return truncate_to_sentences(text, max_sentences)
