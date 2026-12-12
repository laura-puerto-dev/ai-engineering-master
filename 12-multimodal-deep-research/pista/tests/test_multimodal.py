import base64
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import multimodal
import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from multimodal import build_image_content, encode_image
from prompts import IMAGE_EXTRACTION_PROMPT, TTS_SUMMARY_PROMPT


def create_wav_file(path: Path, duration: float) -> None:
    sample_rate = 8000
    frame_count = int(sample_rate * duration)

    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes(b"\x00\x00" * frame_count)


def mock_realtime_connection(
    monkeypatch: pytest.MonkeyPatch,
    events: list[SimpleNamespace],
) -> Mock:
    connection = Mock()
    connection.__iter__ = Mock(return_value=iter(events))

    mock_client = Mock()
    mock_client.realtime.connect.return_value.__enter__ = Mock(return_value=connection)
    mock_client.realtime.connect.return_value.__exit__ = Mock(return_value=False)

    monkeypatch.setattr(multimodal, "client", mock_client)
    monkeypatch.setenv("TTS_MODEL_ID", "test-tts-model")

    return mock_client


def test_encode_image(tmp_path: Path) -> None:
    image_path = tmp_path / "image.png"
    image_data = b"sample image data"
    image_path.write_bytes(image_data)

    result = encode_image(image_path)

    assert base64.b64decode(result) == image_data


@pytest.mark.parametrize(
    ("extension", "mime_type"),
    [
        (".png", "image/png"),
        (".jpg", "image/jpeg"),
        (".jpeg", "image/jpeg"),
        (".webp", "image/webp"),
        (".gif", "image/gif"),
        (".PNG", "image/png"),
    ],
)
def test_build_image_content(
    tmp_path: Path,
    extension: str,
    mime_type: str,
) -> None:
    image_path = tmp_path / f"image{extension}"
    image_data = b"sample image data"
    image_path.write_bytes(image_data)

    result = build_image_content(image_path)

    assert result["type"] == "image"
    assert result["mime_type"] == mime_type
    assert base64.b64decode(result["base64"]) == image_data


def test_build_image_content_unsupported_format(tmp_path: Path) -> None:
    image_path = tmp_path / "image.bmp"
    image_path.write_bytes(b"sample image data")

    with pytest.raises(ValueError, match="Unsupported image format"):
        build_image_content(image_path)


def test_encode_image_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        encode_image(tmp_path / "missing.png")


def test_extract_image_text(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image_path = tmp_path / "image.png"
    image_path.write_bytes(b"sample image data")

    expected_text = "Calculate 3/4 + 2/5."

    mock_model = Mock()
    mock_model.invoke.return_value = AIMessage(content=expected_text)

    monkeypatch.setattr(multimodal, "chat_model", mock_model)

    result = multimodal.extract_image_text(image_path)

    assert result == expected_text

    mock_model.invoke.assert_called_once()

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 2
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == IMAGE_EXTRACTION_PROMPT
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == [
        {
            "type": "text",
            "text": "Extract the content of this image.",
        },
        multimodal.build_image_content(image_path),
    ]


@pytest.mark.parametrize("duration", [0.5, 15, 30])
def test_validate_audio_valid(
    tmp_path: Path,
    duration: float,
) -> None:
    audio_path = tmp_path / "audio.wav"
    create_wav_file(audio_path, duration)

    multimodal.validate_audio(audio_path)


@pytest.mark.parametrize(
    ("duration", "expected_error"),
    [
        (0, "Audio file is empty"),
        (30.1, "Audio duration cannot exceed 30 seconds"),
    ],
)
def test_validate_audio_invalid_duration(
    tmp_path: Path,
    duration: float,
    expected_error: str,
) -> None:
    audio_path = tmp_path / "audio.wav"
    create_wav_file(audio_path, duration)

    with pytest.raises(ValueError, match=expected_error):
        multimodal.validate_audio(audio_path)


def test_validate_audio_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Audio file does not exist"):
        multimodal.validate_audio(tmp_path / "missing.wav")


def test_validate_audio_unsupported_format(tmp_path: Path) -> None:
    audio_path = tmp_path / "audio.mp3"
    audio_path.write_bytes(b"sample audio data")

    with pytest.raises(ValueError, match="Only WAV audio files are supported"):
        multimodal.validate_audio(audio_path)


def test_validate_audio_corrupted_file(tmp_path: Path) -> None:
    audio_path = tmp_path / "audio.wav"
    audio_path.write_bytes(b"invalid WAV content")

    with pytest.raises(ValueError, match="Invalid WAV audio file"):
        multimodal.validate_audio(audio_path)


def test_transcribe_audio(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    audio_path = tmp_path / "audio.wav"
    create_wav_file(audio_path, duration=1)

    expected_text = "¿Cómo puedo explicar las fracciones?"

    mock_client = Mock()
    mock_client.audio.transcriptions.create.return_value = Mock(text=expected_text)

    monkeypatch.setattr(multimodal, "client", mock_client)
    monkeypatch.setenv("STT_MODEL_ID", "test-stt-model")

    result = multimodal.transcribe_audio(audio_path)

    assert result == expected_text

    mock_client.audio.transcriptions.create.assert_called_once()

    kwargs = mock_client.audio.transcriptions.create.call_args.kwargs

    assert kwargs["model"] == "test-stt-model"
    assert kwargs["language"] == "es"
    assert Path(kwargs["file"].name) == audio_path
    assert kwargs["file"].closed


def test_transcribe_audio_rejects_invalid_audio(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    audio_path = tmp_path / "audio.wav"
    create_wav_file(audio_path, duration=31)

    mock_client = Mock()
    monkeypatch.setattr(multimodal, "client", mock_client)

    with pytest.raises(ValueError, match="Audio duration cannot exceed 30 seconds"):
        multimodal.transcribe_audio(audio_path)

    mock_client.audio.transcriptions.create.assert_not_called()


@pytest.mark.parametrize(
    ("model_response", "expected_text"),
    [
        (
            "Una fracción representa una parte de un todo.",
            "Una fracción representa una parte de un todo.",
        ),
        (
            "Primera frase. Segunda frase. Tercera frase.",
            "Primera frase. Segunda frase. Tercera frase.",
        ),
        (
            "Primera frase. Segunda frase. Tercera frase. Cuarta frase.",
            "Primera frase. Segunda frase. Tercera frase.",
        ),
        (
            "¿Qué es una fracción? ¡Veamos un ejemplo! Tercera frase. Cuarta frase.",
            "¿Qué es una fracción? ¡Veamos un ejemplo! Tercera frase.",
        ),
        (
            "  Una fracción representa una parte de un todo.  ",
            "Una fracción representa una parte de un todo.",
        ),
    ],
)
def test_prepare_audio_text(
    monkeypatch: pytest.MonkeyPatch,
    model_response: str,
    expected_text: str,
) -> None:
    mock_model = Mock()
    mock_model.invoke.return_value = AIMessage(content=model_response)

    monkeypatch.setattr(multimodal, "chat_model", mock_model)

    original_text = "Explain fractions to a parent."

    result = multimodal.prepare_audio_text(original_text)

    assert result == expected_text

    mock_model.invoke.assert_called_once()

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 2
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == TTS_SUMMARY_PROMPT
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == original_text


@pytest.mark.parametrize("model_response", ["", "   "])
def test_prepare_audio_text_empty_response(
    monkeypatch: pytest.MonkeyPatch,
    model_response: str,
) -> None:
    mock_model = Mock()
    mock_model.invoke.return_value = AIMessage(content=model_response)

    monkeypatch.setattr(multimodal, "chat_model", mock_model)

    with pytest.raises(ValueError, match="No text generated for audio"):
        multimodal.prepare_audio_text("Explain fractions.")


def test_generate_audio(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output_path = tmp_path / "response.wav"

    first_chunk = b"\x01\x00" * 100
    second_chunk = b"\x02\x00" * 100

    events = [
        SimpleNamespace(
            type="response.output_audio.delta",
            delta=base64.b64encode(first_chunk).decode("utf-8"),
        ),
        SimpleNamespace(
            type="response.output_audio.delta",
            delta=base64.b64encode(second_chunk).decode("utf-8"),
        ),
        SimpleNamespace(
            type="response.done",
            response=SimpleNamespace(status="completed"),
        ),
    ]

    mock_client = mock_realtime_connection(monkeypatch, events)

    multimodal.generate_audio("Una fracción representa una parte.", output_path)

    mock_client.realtime.connect.assert_called_once_with(model="test-tts-model")

    assert output_path.is_file()

    with wave.open(str(output_path), "rb") as audio:
        assert audio.getnchannels() == 1
        assert audio.getsampwidth() == 2
        assert audio.getframerate() == 24000
        assert audio.getnframes() == 200
        assert audio.readframes(200) == first_chunk + second_chunk


@pytest.mark.parametrize(
    ("events", "expected_error"),
    [
        (
            [
                SimpleNamespace(
                    type="error",
                    error=SimpleNamespace(message="Realtime API error"),
                )
            ],
            "Realtime API error",
        ),
        (
            [
                SimpleNamespace(
                    type="response.done",
                    response=SimpleNamespace(status="failed"),
                )
            ],
            "failed",
        ),
        (
            [
                SimpleNamespace(
                    type="response.done",
                    response=SimpleNamespace(status="completed"),
                )
            ],
            "No audio received",
        ),
        (
            [],
            "Connection closed before completion",
        ),
    ],
)
def test_generate_audio_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    events: list[SimpleNamespace],
    expected_error: str,
) -> None:
    output_path = tmp_path / "response.wav"

    mock_realtime_connection(monkeypatch, events)

    with pytest.raises(RuntimeError, match=expected_error):
        multimodal.generate_audio("Sample text.", output_path)

    assert not output_path.exists()
