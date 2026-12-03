"""Gemini multimodal understanding (`understand`, R03-R05).

GeminiUnderstander combines a page image and/or a spoken question into
one structured call (feasibility.md section 5 confirmed one call is
enough for `understand`). `google.genai` is imported lazily inside
`__init__`/`understand`, never at module level, so tests can inject a
fake SDK via `sys.modules` before constructing the real client -- the
same convention already used for
`policy_consultant.ClaudeAnswerGenerator`.

Verified directly against the installed `google-genai` SDK (3.6.x)
before writing this, per the Phase 0 lesson in feasibility.md ("verify
against a live call, not documentation alone"):
- `types.GenerateContentConfig` accepts `response_mime_type` and
  `response_schema` (a pydantic model class).
- `GenerateContentResponse.parsed` already holds the schema-validated
  pydantic instance -- the SDK itself calls
  `response_schema.model_validate_json(...)` internally and swallows
  any `ValueError` (including `pydantic.ValidationError` and
  `json.JSONDecodeError`), leaving `parsed=None` on failure rather than
  raising. So this module never re-parses `response.text` itself or
  catches `pydantic.ValidationError` directly -- `response.parsed is
  None` is already the complete signal for "did not match the expected
  structure".
- `types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))`
  disables the SDK's own automatic retries (default is 5 attempts) --
  the brief's "at most one retry for transient errors" policy belongs
  to whichever node integrates this client (Phase 3), not to the SDK
  retrying silently underneath it.
- `types.GenerateContentConfig` accepts `system_instruction` as a plain
  `str`, so the fixed instruction text is kept out of `contents`
  (which should only ever hold the untrusted image/audio data) and
  sent the way the SDK models an actual system prompt.

GeminiUnderstander assumes `image_path`/`audio_path` have already
passed `validation.validate_image`/`validate_audio` -- this module
never re-validates magic bytes, size or duration itself. In Phase 3,
that is `ingest`'s job, run before `understand` is ever called.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, TypedDict

from pydantic import BaseModel

from pista.prompts import UNDERSTAND_PROMPT
from pista.validation import detect_image_mime_type


class Understanding(TypedDict):
    page_text: str | None
    question: str | None
    subject: str | None
    topic: str | None


class Understander(Protocol):
    def understand(self, *, image_path: Path | None, audio_path: Path | None) -> Understanding: ...


class UnderstandingError(Exception):
    """Raised only when the response can't be trusted: a safety
    block/refusal, no usable parsed output, or a response that isn't
    coherent with what was actually sent -- missing the field required
    for a submitted modality, or containing a field for a modality that
    was never sent. Real google.genai transport errors (rate limits,
    connection, 4xx/5xx) propagate unmodified -- a future `understand`
    graph node (Phase 3) applies the brief's retry policy using the
    SDK's own error types, same rationale as
    policy_consultant.AnswerGenerationError.
    """


class _UnderstandingSchema(BaseModel):
    """Only ever used as the response_schema passed to
    generate_content() below -- never exposed outside this module.
    """

    page_text: str | None = None
    question: str | None = None
    subject: str | None = None
    topic: str | None = None


class GeminiUnderstander:
    def __init__(self, *, api_key: str, model: str) -> None:
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise ImportError(
                "google-genai is required for multimodal understanding. "
                "It is a core project dependency -- run `uv sync`."
            ) from exc

        http_options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
        self._client = genai.Client(api_key=api_key, http_options=http_options)
        self._model = model

    def understand(self, *, image_path: Path | None, audio_path: Path | None) -> Understanding:
        from google.genai import types

        if image_path is None and audio_path is None:
            raise ValueError("understand() requires at least one of image_path or audio_path")

        parts: list[types.Part] = []
        if image_path is not None:
            image_bytes = image_path.read_bytes()
            parts.append(
                types.Part.from_bytes(
                    data=image_bytes, mime_type=detect_image_mime_type(image_bytes)
                )
            )
        if audio_path is not None:
            parts.append(
                types.Part.from_bytes(data=audio_path.read_bytes(), mime_type="audio/wav")
            )

        response = self._client.models.generate_content(
            model=self._model,
            # list[Part] is a subset of the SDK's accepted content union,
            # but mypy's list invariance rejects it as not an exact match
            # -- verified directly against the installed SDK that a plain
            # list of Part objects is the documented, working call shape.
            contents=parts,  # type: ignore[arg-type]
            # Pyright's pydantic plugin doesn't resolve populate_by_name=True
            # on this model (it uses defer_build=True, which appears to stop
            # Pyright from seeing that config), so it only recognizes the
            # camelCase aliases and flags these snake_case field names as
            # unknown parameters. Verified directly against the installed
            # SDK (model_config shows populate_by_name=True) and by the
            # real-SDK call in
            # test_multimodal.py::test_installed_sdk_accepts_the_arguments_our_call_site_uses
            # that this exact kwarg shape works at runtime. mypy, the
            # project's actual type checker, has no issue with this call.
            config=types.GenerateContentConfig(
                system_instruction=UNDERSTAND_PROMPT,  # pyright: ignore[reportCallIssue]
                response_mime_type="application/json",  # pyright: ignore[reportCallIssue]
                response_schema=_UnderstandingSchema,  # pyright: ignore[reportCallIssue]
            ),
        )

        if response.prompt_feedback is not None and response.prompt_feedback.block_reason:
            raise UnderstandingError(
                "the model blocked the request "
                f"(block_reason={response.prompt_feedback.block_reason})"
            )

        candidates = response.candidates or []
        finish_reason = candidates[0].finish_reason if candidates else None
        if finish_reason is not None and finish_reason != types.FinishReason.STOP:
            raise UnderstandingError(
                f"the model did not complete normally (finish_reason={finish_reason})"
            )

        parsed = response.parsed
        if not isinstance(parsed, _UnderstandingSchema):
            raise UnderstandingError(
                "the provider's response did not match the expected structure"
            )

        page_text = _normalize(parsed.page_text)
        question = _normalize(parsed.question)
        subject = _normalize(parsed.subject)
        topic = _normalize(parsed.topic)

        if image_path is not None and page_text is None:
            raise UnderstandingError(
                "the provider's response is missing page_text for the submitted image"
            )
        if image_path is None and page_text is not None:
            raise UnderstandingError(
                "the provider's response included page_text with no image submitted"
            )
        if audio_path is not None and question is None:
            raise UnderstandingError(
                "the provider's response is missing question for the submitted audio"
            )
        if audio_path is None and question is not None:
            raise UnderstandingError(
                "the provider's response included question with no audio submitted"
            )

        return Understanding(page_text=page_text, question=question, subject=subject, topic=topic)


def _normalize(text: str | None) -> str | None:
    if text is None:
        return None
    stripped = text.strip()
    return stripped or None
