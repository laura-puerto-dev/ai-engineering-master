from pathlib import Path
from unittest.mock import Mock

import main as main_module
import pytest
from langchain_core.messages import AIMessage, HumanMessage


@pytest.fixture
def mock_graph(monkeypatch: pytest.MonkeyPatch) -> Mock:
    workflow = Mock()
    workflow.invoke.return_value = {"messages": [AIMessage(content="Sample response.")]}

    monkeypatch.setattr(main_module, "graph", workflow)

    return workflow


def test_main_basic_conversation(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "builtins.input",
        Mock(side_effect=["What is a fraction?", "exit"]),
    )

    main_module.main()

    mock_graph.invoke.assert_called_once()

    call = mock_graph.invoke.call_args
    message = call.args[0]["messages"][0]

    assert isinstance(message, HumanMessage)
    assert message.content == "What is a fraction?"
    assert message.additional_kwargs == {}
    assert call.kwargs["config"]["configurable"]["thread_id"] == "pista-001"

    output = capsys.readouterr().out

    assert "Pista: Sample response." in output


def test_main_ignores_empty_input(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
) -> None:
    monkeypatch.setattr(
        "builtins.input",
        Mock(side_effect=["", "   ", "EXIT"]),
    )

    main_module.main()

    mock_graph.invoke.assert_not_called()


def test_main_switches_thread(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "builtins.input",
        Mock(
            side_effect=[
                "Explain fractions.",
                "/thread pista-002",
                "Explain density.",
                "/thread pista-001",
                "Give me another example.",
                "exit",
            ]
        ),
    )

    main_module.main()

    assert mock_graph.invoke.call_count == 3

    calls = mock_graph.invoke.call_args_list

    thread_ids = [call.kwargs["config"]["configurable"]["thread_id"] for call in calls]

    assert thread_ids == ["pista-001", "pista-002", "pista-001"]

    output = capsys.readouterr().out

    assert "Conversación activa: pista-002" in output
    assert "Conversación activa: pista-001" in output


def test_main_rejects_empty_thread_id(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "builtins.input",
        Mock(side_effect=["/thread", "Explain fractions.", "exit"]),
    )

    main_module.main()

    mock_graph.invoke.assert_called_once()

    call = mock_graph.invoke.call_args

    assert call.kwargs["config"]["configurable"]["thread_id"] == "pista-001"

    output = capsys.readouterr().out

    assert "Uso: /thread <id>" in output


def test_main_multimodal_input(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    image_path = tmp_path / "exercise.png"
    audio_path = tmp_path / "question.wav"

    image_path.touch()
    audio_path.touch()

    mock_extract = Mock(return_value="Calculate 3/4 + 2/5.")
    mock_transcribe = Mock(return_value="How can I explain fractions?")
    mock_validate = Mock()

    monkeypatch.setattr(main_module, "extract_image_text", mock_extract)
    monkeypatch.setattr(main_module, "transcribe_audio", mock_transcribe)
    monkeypatch.setattr(main_module, "validate_audio", mock_validate)

    monkeypatch.setattr(
        "builtins.input",
        Mock(
            side_effect=[
                f"/image {image_path}",
                f"/audio {audio_path}",
                "Help me explain this exercise.",
                "Give me another hint.",
                "exit",
            ]
        ),
    )

    main_module.main()

    mock_validate.assert_called_once_with(audio_path)
    mock_extract.assert_called_once_with(image_path)
    mock_transcribe.assert_called_once_with(audio_path)

    assert mock_graph.invoke.call_count == 2

    calls = mock_graph.invoke.call_args_list

    first_message = calls[0].args[0]["messages"][0]
    second_message = calls[1].args[0]["messages"][0]

    assert first_message.content == "Help me explain this exercise."
    assert first_message.additional_kwargs == {
        "image_path": str(image_path),
        "image_text": "Calculate 3/4 + 2/5.",
        "audio_path": str(audio_path),
        "audio_text": "How can I explain fractions?",
    }

    assert second_message.content == "Give me another hint."
    assert second_message.additional_kwargs == {}

    output = capsys.readouterr().out

    assert "Imagen adjuntada: exercise.png" in output
    assert "Audio adjuntado: question.wav" in output


def test_main_rejects_missing_image(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    image_path = tmp_path / "missing.png"

    mock_extract = Mock()
    monkeypatch.setattr(main_module, "extract_image_text", mock_extract)

    monkeypatch.setattr(
        "builtins.input",
        Mock(
            side_effect=[
                f"/image {image_path}",
                "Explain fractions.",
                "exit",
            ]
        ),
    )

    main_module.main()

    mock_extract.assert_not_called()
    mock_graph.invoke.assert_called_once()

    message = mock_graph.invoke.call_args.args[0]["messages"][0]

    assert message.additional_kwargs == {}

    output = capsys.readouterr().out

    assert "Error: el archivo no existe o no es válido." in output


def test_main_rejects_invalid_audio(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    audio_path = tmp_path / "invalid.wav"

    mock_validate = Mock(side_effect=ValueError("Invalid WAV audio file."))
    mock_transcribe = Mock()

    monkeypatch.setattr(main_module, "validate_audio", mock_validate)
    monkeypatch.setattr(main_module, "transcribe_audio", mock_transcribe)

    monkeypatch.setattr(
        "builtins.input",
        Mock(
            side_effect=[
                f"/audio {audio_path}",
                "Explain fractions.",
                "exit",
            ]
        ),
    )

    main_module.main()

    mock_validate.assert_called_once_with(audio_path)
    mock_transcribe.assert_not_called()
    mock_graph.invoke.assert_called_once()

    message = mock_graph.invoke.call_args.args[0]["messages"][0]

    assert message.additional_kwargs == {}

    output = capsys.readouterr().out

    assert "Error: Invalid WAV audio file." in output


def test_main_clears_attachments_on_thread_switch(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    tmp_path: Path,
) -> None:
    image_path = tmp_path / "exercise.png"
    audio_path = tmp_path / "question.wav"

    image_path.touch()
    audio_path.touch()

    mock_extract = Mock()
    mock_transcribe = Mock()
    mock_validate = Mock()

    monkeypatch.setattr(main_module, "extract_image_text", mock_extract)
    monkeypatch.setattr(main_module, "transcribe_audio", mock_transcribe)
    monkeypatch.setattr(main_module, "validate_audio", mock_validate)

    monkeypatch.setattr(
        "builtins.input",
        Mock(
            side_effect=[
                f"/image {image_path}",
                f"/audio {audio_path}",
                "/thread pista-002",
                "Explain density.",
                "/thread pista-001",
                "Explain fractions.",
                "exit",
            ]
        ),
    )

    main_module.main()

    mock_validate.assert_called_once_with(audio_path)
    mock_extract.assert_not_called()
    mock_transcribe.assert_not_called()

    assert mock_graph.invoke.call_count == 2

    calls = mock_graph.invoke.call_args_list

    first_message = calls[0].args[0]["messages"][0]
    second_message = calls[1].args[0]["messages"][0]

    assert first_message.content == "Explain density."
    assert first_message.additional_kwargs == {}
    assert calls[0].kwargs["config"]["configurable"]["thread_id"] == "pista-002"

    assert second_message.content == "Explain fractions."
    assert second_message.additional_kwargs == {}
    assert calls[1].kwargs["config"]["configurable"]["thread_id"] == "pista-001"


def test_main_generates_audio(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    mock_last_response = Mock(return_value="Full educational response.")
    mock_prepare = Mock(return_value="Short spoken response.")
    mock_generate = Mock()

    monkeypatch.setattr(main_module, "get_last_assistant_response", mock_last_response)
    monkeypatch.setattr(main_module, "prepare_audio_text", mock_prepare)
    monkeypatch.setattr(main_module, "generate_audio", mock_generate)

    monkeypatch.setattr(
        "builtins.input",
        Mock(side_effect=["/thread pista-002", "/tts", "exit"]),
    )

    main_module.main()

    mock_last_response.assert_called_once_with("pista-002")
    mock_prepare.assert_called_once_with("Full educational response.")
    mock_generate.assert_called_once_with(
        "Short spoken response.",
        Path("outputs/response.wav"),
    )

    assert (tmp_path / "outputs").is_dir()

    mock_graph.invoke.assert_not_called()

    output = capsys.readouterr().out

    assert "Pista (audio): Short spoken response." in output
    assert "Audio generado:" in output


def test_main_tts_without_previous_response(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    mock_last_response = Mock(return_value=None)
    mock_prepare = Mock()
    mock_generate = Mock()

    monkeypatch.setattr(main_module, "get_last_assistant_response", mock_last_response)
    monkeypatch.setattr(main_module, "prepare_audio_text", mock_prepare)
    monkeypatch.setattr(main_module, "generate_audio", mock_generate)

    monkeypatch.setattr(
        "builtins.input",
        Mock(side_effect=["/tts", "exit"]),
    )

    main_module.main()

    mock_last_response.assert_called_once_with("pista-001")
    mock_prepare.assert_not_called()
    mock_generate.assert_not_called()
    mock_graph.invoke.assert_not_called()

    output = capsys.readouterr().out

    assert "No hay ninguna respuesta para convertir en audio." in output


def test_main_tts_error_preserves_conversation(
    monkeypatch: pytest.MonkeyPatch,
    mock_graph: Mock,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    mock_last_response = Mock(return_value="Previous response.")
    mock_prepare = Mock(return_value="Short spoken response.")
    mock_generate = Mock(side_effect=RuntimeError("Audio generation failed."))

    monkeypatch.setattr(main_module, "get_last_assistant_response", mock_last_response)
    monkeypatch.setattr(main_module, "prepare_audio_text", mock_prepare)
    monkeypatch.setattr(main_module, "generate_audio", mock_generate)

    monkeypatch.setattr(
        "builtins.input",
        Mock(
            side_effect=[
                "/thread pista-002",
                "/tts",
                "Give me another example.",
                "exit",
            ]
        ),
    )

    main_module.main()

    mock_last_response.assert_called_once_with("pista-002")
    mock_prepare.assert_called_once_with("Previous response.")
    mock_generate.assert_called_once()

    mock_graph.invoke.assert_called_once()

    call = mock_graph.invoke.call_args
    message = call.args[0]["messages"][0]

    assert message.content == "Give me another example."
    assert call.kwargs["config"]["configurable"]["thread_id"] == "pista-002"

    output = capsys.readouterr().out

    assert "Error al generar el audio: Audio generation failed." in output
    assert "Pista: Sample response." in output
