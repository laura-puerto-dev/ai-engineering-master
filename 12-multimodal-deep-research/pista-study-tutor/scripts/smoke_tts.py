"""Validates OpenAITTSClient against the real OpenAI API with a fixed,
<=3-sentence Spanish coaching sample, then runs the real output back
through validate_audio() -- exercising the Phase 2 RIFF-chunk duration
parser against an actual gpt-4o-mini-tts WAV, not only synthetic
fixtures.

Requires OPENAI_API_KEY and consumes API credits -- run only with
approval, per CLAUDE.md.

Before the real call: the output path is checked to resolve inside
settings.storage_root, and the sample text is checked against the
three-sentence limit (R06) -- both checked here, before synthesize()
is ever invoked, not after.

Usage: uv run python scripts/smoke_tts.py
"""

from __future__ import annotations

from pista.config import get_settings
from pista.tts import OpenAITTSClient, count_sentences
from pista.validation import resolve_within_storage_root, validate_audio

SAMPLE_SPOKEN_SUMMARY_ES = (
    "El ejercicio pide relacionar cada río con su vertiente. Pídele que trace el "
    "Ebro y el Tajo desde su nacimiento hasta su desembocadura. Así verá él mismo "
    "por qué van a mares distintos."
)
MAX_SENTENCES = 3


def main() -> None:
    settings = get_settings()

    sentence_count = count_sentences(SAMPLE_SPOKEN_SUMMARY_ES)
    if sentence_count > MAX_SENTENCES:
        raise SystemExit(
            f"SAMPLE_SPOKEN_SUMMARY_ES has {sentence_count} sentences, "
            f"exceeding the {MAX_SENTENCES}-sentence limit (R06) -- fix the sample "
            "text before making a real TTS call."
        )

    out_path = resolve_within_storage_root(
        settings.storage_root / "outputs" / "smoke_tts.wav", settings.storage_root
    )

    client = OpenAITTSClient(
        api_key=settings.openai_api_key.get_secret_value(),
        model=settings.tts_model_id,
        voice=settings.tts_voice,
    )

    print(f"Model: {settings.tts_model_id}")
    print(f"Voice: {settings.tts_voice}")
    print(f"Text ({sentence_count} sentences): {SAMPLE_SPOKEN_SUMMARY_ES}")

    client.synthesize(text=SAMPLE_SPOKEN_SUMMARY_ES, out_path=out_path)

    info = validate_audio(out_path)
    print(f"\nWrote {out_path} ({out_path.stat().st_size} bytes)")
    print(f"Validated: {info.duration_s:.1f}s, {info.sample_rate} Hz, {info.channels} ch")
    print(
        "\nListen for: Spanish (Spain) pronunciation, correct content, and that it "
        "sounds like ~3 sentences. No style instructions are sent (decided "
        "2026-12-02, PLAN.md log) -- this is the model's default tone."
    )


if __name__ == "__main__":
    main()
