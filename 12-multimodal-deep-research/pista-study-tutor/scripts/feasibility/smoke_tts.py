# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "openai",
#     "python-dotenv",
# ]
# ///
"""Phase 0 throwaway feasibility check — TTS (R06).

Synthesizes a short Spanish sentence with three candidate voices (for the
human to listen to and pick one) and the demo scenario's parent question,
reused as input audio by smoke_multimodal.py.

Not part of the delivered application: no quality tooling, no reuse beyond
Phase 0. Requires OPENAI_API_KEY in the environment (e.g. a local, untracked
.env, never committed or read by the assistant) and consumes API credits —
run only with approval, per CLAUDE.md.

Usage: uv run scripts/feasibility/smoke_tts.py
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

OUTPUT_DIR = Path(__file__).parent / "output"

# Three well-established candidate voices, to audition.
CANDIDATE_VOICES = ["alloy", "nova", "shimmer"]

SAMPLE_TEXT_ES = (
    "Pregúntale por dónde nace y por dónde desemboca cada río; así lo verá él mismo."
)

# The demo scenario's parent question (brief, section 1).
DEMO_QUESTION_ES = (
    "Mi hijo no entiende por qué el Ebro va al Mediterráneo si el Tajo, que "
    "también está en el centro, va al Atlántico. ¿Cómo se lo explico sin "
    "darle la respuesta?"
)


def synthesize(client: OpenAI, model: str, text: str, voice: str, out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    response = client.audio.speech.create(
        model=model,
        voice=voice,
        input=text,
        response_format="wav",
    )
    response.write_to_file(out_path)
    return out_path.stat().st_size


def main() -> None:
    load_dotenv()
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit(
            "OPENAI_API_KEY is not set. Create a local, untracked .env with "
            "OPENAI_API_KEY=... (never committed, never read by the assistant)."
        )
    model = os.environ.get("TTS_MODEL_ID", "gpt-4o-mini-tts")

    client = OpenAI(api_key=api_key)
    print(f"Model: {model}")

    for voice in CANDIDATE_VOICES:
        print(f"Synthesizing sample with voice '{voice}'...")
        out_path = OUTPUT_DIR / f"voice-{voice}.wav"
        size = synthesize(client, model, SAMPLE_TEXT_ES, voice, out_path)
        print(f"  -> {out_path} ({size} bytes)")

    print("Synthesizing the demo parent question (reused by smoke_multimodal.py)...")
    demo_path = OUTPUT_DIR / "demo-question.wav"
    size = synthesize(client, model, DEMO_QUESTION_ES, CANDIDATE_VOICES[0], demo_path)
    print(f"  -> {demo_path} ({size} bytes)")

    print(
        "\nListen to voice-*.wav and pick one for TTS_MODEL_ID usage "
        "(brief, section 10 open decision)."
    )


if __name__ == "__main__":
    main()
