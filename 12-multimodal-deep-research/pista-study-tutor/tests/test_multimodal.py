from __future__ import annotations

import inspect
import io
import sys
import types as python_types
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from PIL import Image

from pista.multimodal import GeminiUnderstander, Understanding, UnderstandingError

# --- fakes for google.genai (no network, no real SDK types used) -----------


class _FakeFinishReason:
    STOP = "STOP"
    SAFETY = "SAFETY"
    MAX_TOKENS = "MAX_TOKENS"


class _FakePart:
    def __init__(self, data: bytes, mime_type: str) -> None:
        self.data = data
        self.mime_type = mime_type

    @staticmethod
    def from_bytes(*, data: bytes, mime_type: str) -> _FakePart:
        return _FakePart(data, mime_type)


class _FakeHttpRetryOptions:
    def __init__(self, *, attempts: int) -> None:
        self.attempts = attempts


class _FakeHttpOptions:
    def __init__(self, *, retry_options: _FakeHttpRetryOptions) -> None:
        self.retry_options = retry_options


class _FakeGenerateContentConfig:
    def __init__(
        self, *, system_instruction: str, response_mime_type: str, response_schema: type
    ) -> None:
        self.system_instruction = system_instruction
        self.response_mime_type = response_mime_type
        self.response_schema = response_schema


def _install_fake_genai(
    monkeypatch: pytest.MonkeyPatch, response_factory: Callable[[], Any]
) -> SimpleNamespace:
    """Fakes the google.genai SDK end to end via sys.modules, so
    GeminiUnderstander's real parsing/error-branch logic is exercised
    without the network or the real SDK needing to be reachable. Both
    attribute access and sys.modules lookups are wired, since `google`
    is a namespace package and `from google.genai import types` can
    resolve through either path.
    """
    calls: list[SimpleNamespace] = []

    class _FakeModels:
        def generate_content(
            self, *, model: str, contents: list[Any], config: Any
        ) -> Any:
            calls.append(SimpleNamespace(model=model, contents=contents, config=config))
            return response_factory()

    class _FakeClient:
        def __init__(self, *, api_key: str, http_options: Any = None) -> None:
            self.api_key = api_key
            self.http_options = http_options
            self.models = _FakeModels()

    fake_types = python_types.ModuleType("google.genai.types")
    fake_types.Part = _FakePart  # type: ignore[attr-defined]
    fake_types.HttpOptions = _FakeHttpOptions  # type: ignore[attr-defined]
    fake_types.HttpRetryOptions = _FakeHttpRetryOptions  # type: ignore[attr-defined]
    fake_types.GenerateContentConfig = _FakeGenerateContentConfig  # type: ignore[attr-defined]
    fake_types.FinishReason = _FakeFinishReason  # type: ignore[attr-defined]

    fake_genai = python_types.ModuleType("google.genai")
    fake_genai.Client = _FakeClient  # type: ignore[attr-defined]
    fake_genai.types = fake_types  # type: ignore[attr-defined]

    fake_google = python_types.ModuleType("google")
    fake_google.genai = fake_genai  # type: ignore[attr-defined]

    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    return SimpleNamespace(calls=calls)


def _response(
    *,
    parsed: Any = None,
    finish_reason: str | None = _FakeFinishReason.STOP,
    block_reason: str | None = None,
) -> SimpleNamespace:
    candidates = [SimpleNamespace(finish_reason=finish_reason)] if finish_reason else []
    prompt_feedback = SimpleNamespace(block_reason=block_reason) if block_reason else None
    return SimpleNamespace(parsed=parsed, candidates=candidates, prompt_feedback=prompt_feedback)


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), "white").save(buf, format="PNG")
    return buf.getvalue()


# --- tests -------------------------------------------------------------


def test_understand_raises_value_error_when_both_paths_are_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_genai(monkeypatch, lambda: _response())
    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(ValueError):
        client.understand(image_path=None, audio_path=None)


def test_understand_sends_only_an_image_part_when_audio_is_absent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    fake = _install_fake_genai(
        monkeypatch, lambda: _response(parsed=_UnderstandingSchema(page_text="x", question=None))
    )
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    client.understand(image_path=image_path, audio_path=None)

    assert len(fake.calls) == 1
    contents = fake.calls[0].contents
    image_parts = [p for p in contents if isinstance(p, _FakePart)]
    assert len(image_parts) == 1
    assert image_parts[0].mime_type == "image/png"


def test_understand_sends_only_an_audio_part_when_image_is_absent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    fake = _install_fake_genai(
        monkeypatch, lambda: _response(parsed=_UnderstandingSchema(page_text=None, question="x"))
    )
    audio_path = tmp_path / "question.wav"
    audio_path.write_bytes(b"not-really-a-wav-but-mime-is-fixed")

    client = GeminiUnderstander(api_key="key", model="model")
    client.understand(image_path=None, audio_path=audio_path)

    contents = fake.calls[0].contents
    audio_parts = [p for p in contents if isinstance(p, _FakePart)]
    assert len(audio_parts) == 1
    assert audio_parts[0].mime_type == "audio/wav"


def test_understand_sends_both_image_and_audio_parts_with_correct_mime_types(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    fake = _install_fake_genai(
        monkeypatch, lambda: _response(parsed=_UnderstandingSchema(page_text="x", question="y"))
    )
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())
    audio_path = tmp_path / "question.wav"
    audio_path.write_bytes(b"irrelevant-bytes")

    client = GeminiUnderstander(api_key="key", model="model")
    client.understand(image_path=image_path, audio_path=audio_path)

    contents = fake.calls[0].contents
    mime_types = {p.mime_type for p in contents if isinstance(p, _FakePart)}
    assert mime_types == {"image/png", "audio/wav"}
    assert all(isinstance(c, _FakePart) for c in contents)  # no prompt text mixed in
    from pista.prompts import UNDERSTAND_PROMPT

    assert fake.calls[0].config.system_instruction == UNDERSTAND_PROMPT


def test_understand_returns_parsed_fields_on_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    parsed = _UnderstandingSchema(
        page_text="Las vertientes hidrográficas", question="duda sobre el Ebro",
        subject="Geografía e Historia", topic="vertientes",
    )
    _install_fake_genai(monkeypatch, lambda: _response(parsed=parsed))
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())
    audio_path = tmp_path / "question.wav"
    audio_path.write_bytes(b"irrelevant-bytes")

    client = GeminiUnderstander(api_key="key", model="model")
    result = client.understand(image_path=image_path, audio_path=audio_path)

    assert result == Understanding(
        page_text="Las vertientes hidrográficas",
        question="duda sobre el Ebro",
        subject="Geografía e Historia",
        topic="vertientes",
    )


def test_understand_raises_understanding_error_when_response_has_no_usable_parsed_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_fake_genai(monkeypatch, lambda: _response(parsed=None))
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError):
        client.understand(image_path=image_path, audio_path=None)


def test_understand_raises_understanding_error_when_image_only_response_has_no_page_text(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    empty = _UnderstandingSchema(page_text=None, question=None, subject=None, topic=None)
    _install_fake_genai(monkeypatch, lambda: _response(parsed=empty))
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="missing page_text"):
        client.understand(image_path=image_path, audio_path=None)


def test_understand_raises_understanding_error_when_audio_only_response_has_no_question(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    empty = _UnderstandingSchema(page_text=None, question=None, subject=None, topic=None)
    _install_fake_genai(monkeypatch, lambda: _response(parsed=empty))
    audio_path = tmp_path / "question.wav"
    audio_path.write_bytes(b"irrelevant-bytes")

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="missing question"):
        client.understand(image_path=None, audio_path=audio_path)


def test_understand_raises_understanding_error_when_both_sent_but_one_field_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Partial understanding: both modalities were sent, but the model
    only grounded one of them."""
    from pista.multimodal import _UnderstandingSchema

    partial = _UnderstandingSchema(page_text="x", question=None, subject=None, topic=None)
    _install_fake_genai(monkeypatch, lambda: _response(parsed=partial))
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())
    audio_path = tmp_path / "question.wav"
    audio_path.write_bytes(b"irrelevant-bytes")

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="missing question"):
        client.understand(image_path=image_path, audio_path=audio_path)


def test_understand_raises_understanding_error_when_response_has_page_text_but_no_image_sent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Rejects content for a modality that was never sent -- here the
    model hallucinates page_text when only audio was submitted."""
    from pista.multimodal import _UnderstandingSchema

    hallucinated = _UnderstandingSchema(page_text="x", question="y", subject=None, topic=None)
    _install_fake_genai(monkeypatch, lambda: _response(parsed=hallucinated))
    audio_path = tmp_path / "question.wav"
    audio_path.write_bytes(b"irrelevant-bytes")

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="no image submitted"):
        client.understand(image_path=None, audio_path=audio_path)


def test_understand_raises_understanding_error_when_response_has_question_but_no_audio_sent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Rejects content for a modality that was never sent -- here the
    model hallucinates a question when only an image was submitted."""
    from pista.multimodal import _UnderstandingSchema

    hallucinated = _UnderstandingSchema(page_text="x", question="y", subject=None, topic=None)
    _install_fake_genai(monkeypatch, lambda: _response(parsed=hallucinated))
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="no audio submitted"):
        client.understand(image_path=image_path, audio_path=None)


def test_understand_treats_whitespace_only_fields_as_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    whitespace_only = _UnderstandingSchema(
        page_text="   ", question=None, subject=None, topic=None
    )
    _install_fake_genai(monkeypatch, lambda: _response(parsed=whitespace_only))
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="missing page_text"):
        client.understand(image_path=image_path, audio_path=None)


def test_understand_strips_surrounding_whitespace_from_returned_fields(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from pista.multimodal import _UnderstandingSchema

    padded = _UnderstandingSchema(
        page_text="  Las vertientes  ", question=None, subject="  Geografía  ", topic=None
    )
    _install_fake_genai(monkeypatch, lambda: _response(parsed=padded))
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    result = client.understand(image_path=image_path, audio_path=None)

    assert result == Understanding(
        page_text="Las vertientes", question=None, subject="Geografía", topic=None
    )


def test_understand_raises_understanding_error_on_blocked_prompt(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_fake_genai(
        monkeypatch, lambda: _response(finish_reason=None, block_reason="SAFETY")
    )
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="blocked"):
        client.understand(image_path=image_path, audio_path=None)


def test_understand_raises_understanding_error_on_non_stop_finish_reason(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_fake_genai(
        monkeypatch, lambda: _response(finish_reason=_FakeFinishReason.SAFETY)
    )
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(UnderstandingError, match="finish_reason"):
        client.understand(image_path=image_path, audio_path=None)


def test_understand_propagates_a_real_sdk_transport_error_unwrapped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class _TransportError(Exception):
        pass

    def _raise() -> Any:
        raise _TransportError("rate limited")

    _install_fake_genai(monkeypatch, _raise)
    image_path = tmp_path / "page.png"
    image_path.write_bytes(_png_bytes())

    client = GeminiUnderstander(api_key="key", model="model")
    with pytest.raises(_TransportError):
        client.understand(image_path=image_path, audio_path=None)


def test_constructor_raises_import_error_when_google_genai_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "google", None)
    with pytest.raises(ImportError, match="google-genai"):
        GeminiUnderstander(api_key="key", model="model")


def test_installed_sdk_accepts_the_arguments_our_call_site_uses() -> None:
    pytest.importorskip("google.genai")
    from google import genai
    from google.genai import types
    from google.genai.models import Models

    # generate_content: our kwargs must still be accepted by name.
    inspect.signature(Models.generate_content).bind(
        object(), model="m", contents=["x"], config=None
    )

    # Our retry-disabling call shape against the real SDK.
    http_options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
    assert http_options.retry_options is not None

    # Our structured-output + system_instruction config shape against the real SDK.
    from pista.multimodal import _UnderstandingSchema

    # This call is the proof that these snake_case kwargs work at runtime
    # (model_config has populate_by_name=True) -- Pyright's pydantic plugin
    # doesn't see that (defer_build=True) and only recognizes the camelCase
    # aliases, hence the per-argument ignores. mypy has no issue here.
    config = types.GenerateContentConfig(
        system_instruction="instructions",  # pyright: ignore[reportCallIssue]
        response_mime_type="application/json",  # pyright: ignore[reportCallIssue]
        response_schema=_UnderstandingSchema,  # pyright: ignore[reportCallIssue]
    )
    assert config.response_schema is _UnderstandingSchema
    assert config.system_instruction == "instructions"

    # Our Part construction shape against the real SDK.
    part = types.Part.from_bytes(data=b"x", mime_type="image/png")
    assert part is not None

    # Client constructor accepts http_options by name.
    inspect.signature(genai.Client.__init__).bind(
        object(), api_key="key", http_options=http_options
    )
