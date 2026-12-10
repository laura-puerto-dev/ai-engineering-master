import base64
import mimetypes
import os
import wave
from pathlib import Path

from config import client
from openai.types.responses import ResponseInputImageParam
from prompts import IMAGE_EXTRACTION_PROMPT


def encode_image(image_path: Path) -> str:
    return base64.b64encode(image_path.read_bytes()).decode("utf-8")


def build_image_content(image_path: Path) -> ResponseInputImageParam:
    mime_type, _ = mimetypes.guess_type(image_path.name)

    if mime_type not in {"image/png", "image/jpeg", "image/webp", "image/gif"}:
        raise ValueError(f"Unsupported image format: {image_path.suffix}")

    encoded_image = encode_image(image_path)

    return {
        "type": "input_image",
        "image_url": f"data:{mime_type};base64,{encoded_image}",
        "detail": "auto",
    }


def extract_image_text(image_path: Path) -> str:
    response = client.responses.create(
        model=os.environ["MULTIMODAL_MODEL_ID"],
        instructions=IMAGE_EXTRACTION_PROMPT,
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": "Extract the content of this image.",
                    },
                    build_image_content(image_path),
                ],
            }
        ],
        store=False,
    )

    return response.output_text


def validate_audio(audio_path: Path) -> None:
    if not audio_path.is_file():
        raise ValueError("Audio file does not exist.")

    if audio_path.suffix.lower() != ".wav":
        raise ValueError("Only WAV audio files are supported.")

    try:
        with wave.open(str(audio_path), "rb") as audio:
            duration = audio.getnframes() / audio.getframerate()
    except (wave.Error, EOFError) as exc:
        raise ValueError("Invalid WAV audio file.") from exc

    if duration <= 0:
        raise ValueError("Audio file is empty.")

    if duration > 30:
        raise ValueError("Audio duration cannot exceed 30 seconds.")


def transcribe_audio(audio_path: Path) -> str:
    validate_audio(audio_path)

    with audio_path.open("rb") as audio_file:
        response = client.audio.transcriptions.create(
            model=os.environ["STT_MODEL_ID"],
            file=audio_file,
            language="es",
        )

    return response.text
