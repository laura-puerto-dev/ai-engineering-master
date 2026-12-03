"""Validates GeminiUnderstander against the real Gemini API -- exercises
our Protocol+client exactly as Phase 3 will use it, not a raw SDK call.

Requires GEMINI_API_KEY and consumes API credits -- run only with
approval, per CLAUDE.md.

Before any real call: both input paths are checked to resolve inside
data/samples/ (never outside it, never --image/--audio pointed at
data/private/ or elsewhere), and run through validate_image()/
validate_audio() -- the same checks a future ingest node (Phase 3)
would apply, done here manually since this script runs standalone.

Usage: uv run python scripts/smoke_multimodal.py [--image PATH] [--audio PATH]
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pista.config import get_settings
from pista.multimodal import GeminiUnderstander
from pista.validation import resolve_within_storage_root, validate_audio, validate_image

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_ROOT = REPO_ROOT / "data" / "samples"
DEFAULT_IMAGE = SAMPLES_ROOT / "pages" / "geography-history.png"
DEFAULT_AUDIO = SAMPLES_ROOT / "audio" / "geography-history.wav"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=Path, default=DEFAULT_IMAGE)
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO)
    args = parser.parse_args()

    image_path = resolve_within_storage_root(args.image, SAMPLES_ROOT)
    audio_path = resolve_within_storage_root(args.audio, SAMPLES_ROOT)
    validate_image(image_path)
    validate_audio(audio_path)

    settings = get_settings()
    client = GeminiUnderstander(
        api_key=settings.gemini_api_key.get_secret_value(),
        model=settings.multimodal_model_id,
    )

    print(f"Model: {settings.multimodal_model_id}")
    print(f"Image: {image_path}")
    print(f"Audio: {audio_path}")

    result = client.understand(image_path=image_path, audio_path=audio_path)

    print("\n--- Understanding (single call, image + audio) ---")
    print(f"page_text: {result['page_text']}")
    print(f"question:  {result['question']}")
    print(f"subject:   {result['subject']}")
    print(f"topic:     {result['topic']}")
    print("--- end ---\n")
    print(
        "Check: does page_text mention the rivers (Ebro, Tajo, Guadalquivir, "
        "Miño)? Does question mention the Ebro-vs-Tajo doubt? Are subject/topic "
        "plausible (Geography & History / river basins)?"
    )


if __name__ == "__main__":
    main()
