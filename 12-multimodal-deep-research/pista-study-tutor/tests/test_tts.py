from __future__ import annotations

import inspect
import sys
import types as python_types
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from pista.tts import (
    OpenAITTSClient,
    count_sentences,
    ensure_sentence_limit,
    split_sentences,
    truncate_to_sentences,
)

# --- fakes for the openai SDK (no network) ----------------------------------


def _install_fake_openai(
    monkeypatch: pytest.MonkeyPatch,
    response_factory: Callable[[], Any] | None = None,
) -> SimpleNamespace:
    if response_factory is None:
        response_factory = lambda: SimpleNamespace(  # noqa: E731
            write_to_file=lambda path: Path(path).write_bytes(b"fake-wav-bytes")
        )

    calls: list[SimpleNamespace] = []
    instances: list[Any] = []

    class _FakeSpeech:
        def create(
            self, *, model: str, voice: str, input: str, response_format: str
        ) -> Any:
            calls.append(
                SimpleNamespace(
                    model=model,
                    voice=voice,
                    input=input,
                    response_format=response_format,
                )
            )
            return response_factory()

    class _FakeAudio:
        def __init__(self) -> None:
            self.speech = _FakeSpeech()

    class _FakeOpenAI:
        def __init__(self, *, api_key: str, max_retries: int | None = None) -> None:
            self.api_key = api_key
            self.max_retries = max_retries
            self.audio = _FakeAudio()
            instances.append(self)

    fake_module = python_types.ModuleType("openai")
    fake_module.OpenAI = _FakeOpenAI  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    return SimpleNamespace(calls=calls, instances=instances)


# --- OpenAITTSClient.synthesize ----------------------------------------------


def test_synthesize_writes_bytes_to_out_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_fake_openai(monkeypatch)
    client = OpenAITTSClient(api_key="key", model="model", voice="alloy")

    out_path = tmp_path / "out.wav"
    result = client.synthesize(text="Hola.", out_path=out_path)

    assert result == out_path
    assert out_path.read_bytes() == b"fake-wav-bytes"


def test_synthesize_creates_missing_parent_directories(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_fake_openai(monkeypatch)
    client = OpenAITTSClient(api_key="key", model="model", voice="alloy")

    out_path = tmp_path / "outputs" / "nested" / "out.wav"
    client.synthesize(text="Hola.", out_path=out_path)

    assert out_path.exists()


def test_synthesize_requests_wav_format_and_sends_no_style_instructions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # No `instructions` kwarg is sent (decided 2026-12-02, see
    # src/pista/tts.py's module docstring and PLAN.md's log) -- the fake
    # Speech.create above has no `instructions` parameter at all, so
    # passing one would already fail with a TypeError; this test just
    # pins down the positive call shape we do send.
    fake = _install_fake_openai(monkeypatch)
    client = OpenAITTSClient(api_key="key", model="gpt-4o-mini-tts", voice="alloy")

    client.synthesize(text="Pídele que trace el río.", out_path=tmp_path / "out.wav")

    assert len(fake.calls) == 1
    call = fake.calls[0]
    assert call.model == "gpt-4o-mini-tts"
    assert call.voice == "alloy"
    assert call.input == "Pídele que trace el río."
    assert call.response_format == "wav"


def test_constructor_passes_max_retries_zero_to_the_sdk(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install_fake_openai(monkeypatch)
    OpenAITTSClient(api_key="key", model="model", voice="alloy")

    assert len(fake.instances) == 1
    assert fake.instances[0].max_retries == 0


@pytest.mark.parametrize("text", ["", "   ", "\n\t "])
def test_synthesize_rejects_empty_or_whitespace_only_text(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, text: str
) -> None:
    fake = _install_fake_openai(monkeypatch)
    client = OpenAITTSClient(api_key="key", model="model", voice="alloy")

    with pytest.raises(ValueError, match="non-empty"):
        client.synthesize(text=text, out_path=tmp_path / "out.wav")

    assert fake.calls == []


def test_synthesize_propagates_a_real_rate_limit_error_unwrapped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class _RateLimitError(Exception):
        pass

    def _raise() -> Any:
        raise _RateLimitError("rate limited")

    _install_fake_openai(monkeypatch, _raise)
    client = OpenAITTSClient(api_key="key", model="model", voice="alloy")

    with pytest.raises(_RateLimitError):
        client.synthesize(text="Hola.", out_path=tmp_path / "out.wav")


def test_synthesize_propagates_a_real_connection_error_unwrapped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class _ConnectionError(Exception):
        pass

    def _raise() -> Any:
        raise _ConnectionError("connection failed")

    _install_fake_openai(monkeypatch, _raise)
    client = OpenAITTSClient(api_key="key", model="model", voice="alloy")

    with pytest.raises(_ConnectionError):
        client.synthesize(text="Hola.", out_path=tmp_path / "out.wav")


def test_constructor_raises_import_error_when_openai_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "openai", None)
    with pytest.raises(ImportError, match="openai"):
        OpenAITTSClient(api_key="key", model="model", voice="alloy")


def test_installed_sdk_accepts_the_arguments_our_call_site_uses() -> None:
    from openai import OpenAI
    from openai.resources.audio.speech import Speech

    inspect.signature(Speech.create).bind(
        object(),
        model="gpt-4o-mini-tts",
        voice="alloy",
        input="x",
        response_format="wav",
    )
    inspect.signature(OpenAI.__init__).bind(object(), api_key="key", max_retries=0)


# --- ensure_sentence_limit ----------------------------------------------------


def test_ensure_sentence_limit_returns_text_unchanged_when_within_limit() -> None:
    text = "Una frase. Otra frase. Tercera frase."
    assert ensure_sentence_limit(text, max_sentences=3) == text


def test_ensure_sentence_limit_truncates_when_no_regenerate_given() -> None:
    text = "Uno. Dos. Tres. Cuatro."
    result = ensure_sentence_limit(text, max_sentences=3)
    assert result == "Uno. Dos. Tres."


def test_ensure_sentence_limit_uses_regenerated_text_when_it_satisfies_the_limit() -> None:
    too_long = "Uno. Dos. Tres. Cuatro."
    short_enough = "Corto. Más corto."
    result = ensure_sentence_limit(too_long, max_sentences=3, regenerate=lambda: short_enough)
    assert result == short_enough


def test_ensure_sentence_limit_truncates_the_regenerated_text_when_it_still_overflows() -> None:
    too_long = "Uno. Dos. Tres. Cuatro."
    still_too_long = "A. B. C. D. E."
    calls = {"count": 0}

    def regenerate() -> str:
        calls["count"] += 1
        return still_too_long

    result = ensure_sentence_limit(too_long, max_sentences=3, regenerate=regenerate)

    assert calls["count"] == 1
    assert result == "A. B. C."


def test_ensure_sentence_limit_falls_back_to_truncated_original_when_regenerate_is_empty() -> None:
    too_long = "Uno. Dos. Tres. Cuatro."
    calls = {"count": 0}

    def regenerate() -> str:
        calls["count"] += 1
        return "   "

    result = ensure_sentence_limit(too_long, max_sentences=3, regenerate=regenerate)

    assert calls["count"] == 1
    assert result == "Uno. Dos. Tres."


# --- split_sentences / count_sentences / truncate_to_sentences ---------------


def test_split_sentences_splits_consecutive_sentences_with_no_space_between_them() -> None:
    text = "¿Lo ves?¡Inténtalo!"
    assert split_sentences(text) == ["¿Lo ves?", "¡Inténtalo!"]


def test_split_sentences_counts_two_consecutive_lowercase_starting_sentences() -> None:
    text = "primera frase. segunda frase."
    assert split_sentences(text) == ["primera frase.", "segunda frase."]


def test_split_sentences_handles_a_newline_only_boundary_without_punctuation() -> None:
    text = "Primera frase\nSegunda frase"
    assert split_sentences(text) == ["Primera frase", "Segunda frase"]


def test_split_sentences_returns_empty_list_for_empty_text() -> None:
    assert split_sentences("") == []
    assert split_sentences("   ") == []


def test_count_sentences_returns_zero_for_empty_text() -> None:
    assert count_sentences("") == 0


def test_split_sentences_treats_consecutive_punctuation_as_one_boundary() -> None:
    assert split_sentences("¿Verdad?! Vale.") == ["¿Verdad?!", "Vale."]
    assert split_sentences("Vaya... Sigamos.") == ["Vaya...", "Sigamos."]


def test_split_sentences_handles_spanish_inverted_question_and_exclamation_marks() -> None:
    text = "¿Por qué el Ebro va al Mediterráneo? ¡Buena pregunta!"
    assert split_sentences(text) == [
        "¿Por qué el Ebro va al Mediterráneo?",
        "¡Buena pregunta!",
    ]


def test_split_sentences_does_not_split_on_a_decimal_number() -> None:
    text = "La distancia es de 3.5 km. Recuérdalo."
    assert split_sentences(text) == ["La distancia es de 3.5 km.", "Recuérdalo."]


def test_truncate_to_sentences_joins_with_single_spaces_and_strips() -> None:
    text = "Uno.   Dos.\nTres.  Cuatro."
    assert truncate_to_sentences(text, 2) == "Uno. Dos."


def test_count_sentences_returns_one_for_a_run_on_sentence_with_no_terminal_punctuation() -> None:
    text = "esto es una frase sin puntuacion final"
    assert count_sentences(text) == 1
