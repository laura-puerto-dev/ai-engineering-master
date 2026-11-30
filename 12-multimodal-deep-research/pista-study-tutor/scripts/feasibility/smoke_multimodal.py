# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "google-genai",
#     "python-dotenv",
#     "Pillow",
# ]
# ///
"""Phase 0 throwaway feasibility check — Gemini multimodal understanding (R03-R05).

Draws a minimal synthetic textbook-style page with PIL and sends it, together
with a spoken parent question, to MULTIMODAL_MODEL_ID in a single call. Checks
whether one call is enough to ground a reply on both the page and the
question (brief, section 10 open decision: one vs two calls in `understand`).

Not part of the delivered application: no quality tooling, no reuse beyond
Phase 0. Requires GEMINI_API_KEY in the environment and consumes API
credits — run only with approval, per CLAUDE.md. By default reuses the audio
produced by smoke_tts.py; run that script first, or pass --audio explicitly.

Usage: uv run scripts/feasibility/smoke_multimodal.py [--audio PATH]
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path(__file__).parent / "output"
DEFAULT_AUDIO = OUTPUT_DIR / "demo-question.wav"

RIVERS = [
    "Ebro — vertiente mediterránea",
    "Tajo — vertiente atlántica",
    "Guadalquivir — vertiente atlántica",
    "Miño — vertiente atlántica",
]

PROMPT = (
    "Eres un asistente que ayuda a un padre o madre con los deberes de su hijo "
    "de 1º de ESO. Mira la página adjunta y escucha la pregunta grabada. "
    "Describe brevemente qué pide el ejercicio de la página, resume la duda "
    "concreta que plantea el audio, y confirma si has usado ambas fuentes."
)


def make_synthetic_page(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (800, 600), "white")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.load_default(size=28)
    body_font = ImageFont.load_default(size=20)

    draw.text((40, 30), "Las vertientes hidrográficas de España", fill="black", font=title_font)
    draw.text(
        (40, 90),
        "Relaciona cada río con su vertiente (mediterránea, atlántica o cantábrica):",
        fill="black",
        font=body_font,
    )
    y = 150
    for line in RIVERS:
        draw.text((60, y), f"• {line}", fill="black", font=body_font)
        y += 40

    image.save(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO)
    args = parser.parse_args()

    if not args.audio.exists():
        raise SystemExit(
            f"Audio file not found: {args.audio}\n"
            "Run scripts/feasibility/smoke_tts.py first, or pass --audio."
        )

    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit(
            "GEMINI_API_KEY is not set. Create a local, untracked .env with "
            "GEMINI_API_KEY=... (never committed, never read by the assistant)."
        )

    model = os.environ.get("MULTIMODAL_MODEL_ID", "gemini-3.8-flash")

    page_path = OUTPUT_DIR / "page.png"
    make_synthetic_page(page_path)
    print(f"Synthetic page: {page_path}")

    client = genai.Client(api_key=api_key)
    print(f"Model: {model}")
    print(f"Audio input: {args.audio}")

    response = client.models.generate_content(
        model=model,
        contents=[
            types.Part.from_bytes(data=page_path.read_bytes(), mime_type="image/png"),
            types.Part.from_bytes(data=args.audio.read_bytes(), mime_type="audio/wav"),
            PROMPT,
        ],
    )

    print("\n--- Model response (single call, image + audio) ---")
    print(response.text)
    print("--- end of response ---\n")
    print(
        "Check: does the response reference the rivers from the image AND the "
        "Ebro/Tajo doubt from the audio? If so, one call is enough for `understand`."
    )


if __name__ == "__main__":
    main()
