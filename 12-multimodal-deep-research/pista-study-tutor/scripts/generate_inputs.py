"""Generate the two synthetic demo cases (R03, R04): a textbook-style page
PNG and an adult question WAV for each of the two threads (Geography &
History, Biology & Geology).

Reuses the Geography audio already produced and approved in Fase 0
(`scripts/feasibility/output/demo-question.wav`, voice `alloy`, same
question) instead of calling the TTS API again. Only the new Biology
audio is synthesized for real, via `OPENAI_API_KEY` (billed) — run this
script only with explicit human approval.

Never overwrites an existing audio file by default; pass --force to
regenerate on purpose.

Usage: uv run python scripts/generate_inputs.py [--force]
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont

from pista.config import get_settings

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = REPO_ROOT / "data" / "samples" / "pages"
AUDIO_DIR = REPO_ROOT / "data" / "samples" / "audio"
F0_DEMO_AUDIO = REPO_ROOT / "scripts" / "feasibility" / "output" / "demo-question.wav"

# WAV format confirmed in F0 for gpt-4o-mini-tts (docs/feasibility.md §5):
# PCM 16-bit, 24 kHz, mono, 44-byte canonical header. Used only as a one-off
# spot-check on freshly generated files here, not a general duration method
# (that is validation.py's job in Fase 2).
WAV_SAMPLE_RATE = 24_000
WAV_SAMPLE_WIDTH = 2
WAV_CHANNELS = 1
WAV_HEADER_BYTES = 44
MAX_AUDIO_SECONDS = 30
WARN_AUDIO_SECONDS = 25

GH_TITLE = "Las vertientes hidrográficas de España"
GH_INSTRUCTIONS = "Relaciona cada río con su vertiente (mediterránea, atlántica o cantábrica):"
GH_LINES = [
    "Ebro",
    "Tajo",
    "Guadalquivir",
    "Miño",
]

BG_TITLE = "La célula animal y vegetal"
BG_INSTRUCTIONS = "Indica qué función cumple cada una de estas estructuras celulares."
BG_LINES = [
    "Núcleo",
    "Membrana celular",
    "Cloroplasto",
    "Mitocondria",
]
BG_QUESTION_ES = (
    "Mi hija tiene que decir para qué sirve el cloroplasto y para qué la "
    "mitocondria, pero los confunde. ¿Cómo le explico la diferencia sin "
    "decirle la respuesta del ejercicio?"
)


# ImageFont.load_default() is a bitmap font with no accented-Latin glyphs
# (á, é, í, ó, ú, ñ render as empty boxes) — unusable for Spanish text. Bundle
# a real TrueType font instead of relying on an OS-installed one at a
# guessed path (not portable — e.g. plain Linux/CI images ship none of the
# common guesses). See scripts/assets/NOTICE.md for provenance/licensing.
FONT_PATH = Path(__file__).resolve().parent / "assets" / "DejaVuSans.ttf"


def render_page(title: str, instructions: str, lines: list[str], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (800, 600), "white")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(str(FONT_PATH), 28)
    body_font = ImageFont.truetype(str(FONT_PATH), 20)

    draw.text((40, 30), title, fill="black", font=title_font)
    draw.text((40, 90), instructions, fill="black", font=body_font)
    y = 150
    for line in lines:
        draw.text((60, y), f"• {line}", fill="black", font=body_font)
        y += 40

    image.save(out_path)


def estimate_wav_duration_s(path: Path) -> float:
    size = path.stat().st_size
    frame_bytes = WAV_SAMPLE_RATE * WAV_SAMPLE_WIDTH * WAV_CHANNELS
    return (size - WAV_HEADER_BYTES) / frame_bytes


def check_duration(path: Path) -> None:
    duration = estimate_wav_duration_s(path)
    if duration > MAX_AUDIO_SECONDS:
        raise SystemExit(
            f"{path.name}: estimated duration {duration:.1f}s exceeds the {MAX_AUDIO_SECONDS}s "
            "limit. Shorten the text and regenerate with --force."
        )
    if duration > WARN_AUDIO_SECONDS:
        print(f"  WARNING: {path.name} estimated duration {duration:.1f}s is close to the limit.")


def ensure_geography_audio(force: bool) -> Path:
    out_path = AUDIO_DIR / "geography-history.wav"
    if out_path.exists() and not force:
        print(f"  {out_path} already exists, skipped (reused from Fase 0).")
        return out_path

    if not F0_DEMO_AUDIO.exists():
        raise SystemExit(
            f"Expected Fase 0 audio not found: {F0_DEMO_AUDIO}\n"
            "Run scripts/feasibility/smoke_tts.py first, with approval."
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(F0_DEMO_AUDIO, out_path)
    print(f"  -> {out_path} (copied from Fase 0, voice 'alloy', no API call)")
    return out_path


def ensure_biology_audio(force: bool) -> Path:
    out_path = AUDIO_DIR / "biology-geology.wav"
    if out_path.exists() and not force:
        print(f"  {out_path} already exists, skipped (no API call).")
        return out_path

    # Settings (API key) and the OpenAI client are only needed on this path —
    # regenerating pages with audio already present must not require them.
    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key.get_secret_value())

    out_path.parent.mkdir(parents=True, exist_ok=True)
    response = client.audio.speech.create(
        model=settings.tts_model_id,
        voice=settings.tts_voice,
        input=BG_QUESTION_ES,
        response_format="wav",
    )
    response.write_to_file(out_path)
    print(f"  -> {out_path} (synthesized, real OpenAI TTS call)")
    check_duration(out_path)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate audio files even if they already exist (consumes API credits).",
    )
    args = parser.parse_args()

    print("Rendering synthetic pages...")
    gh_page = PAGES_DIR / "geography-history.png"
    render_page(GH_TITLE, GH_INSTRUCTIONS, GH_LINES, gh_page)
    print(f"  -> {gh_page}")

    bg_page = PAGES_DIR / "biology-geology.png"
    render_page(BG_TITLE, BG_INSTRUCTIONS, BG_LINES, bg_page)
    print(f"  -> {bg_page}")

    print("Preparing audio...")
    gh_audio = ensure_geography_audio(args.force)
    bg_audio = ensure_biology_audio(args.force)

    print("\nGenerated/reused inputs:")
    for path in (gh_page, bg_page, gh_audio, bg_audio):
        print(f"  {path}")
    print(
        "\nManual review needed: open both PNGs (text not clipped, no names, "
        "the solution is not revealed) and listen to both WAVs (duration, "
        "language, content)."
    )


if __name__ == "__main__":
    main()
