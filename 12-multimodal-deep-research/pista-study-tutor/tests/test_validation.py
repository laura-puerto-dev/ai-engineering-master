from __future__ import annotations

import io
import struct
import zlib
from pathlib import Path

import pytest
from PIL import Image

from pista.validation import (
    AUDIO_MAX_BYTES,
    AUDIO_MAX_DURATION_S,
    IMAGE_MAX_BYTES,
    InputValidationError,
    detect_image_mime_type,
    resolve_within_storage_root,
    validate_audio,
    validate_image,
    validate_thread_id,
)

# --- image fixtures -----------------------------------------------------


def _png_bytes(size: tuple[int, int] = (2, 2)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, format="PNG")
    return buf.getvalue()


def _jpeg_bytes(size: tuple[int, int] = (2, 2)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, format="JPEG")
    return buf.getvalue()


_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + chunk_type
        + data
        + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)
    )


def _bomb_png_bytes(width: int, height: int) -> bytes:
    """A PNG whose IHDR declares huge dimensions but whose IDAT is tiny
    garbage -- Pillow's decompression-bomb check fires at Image.open()
    time, based on the declared width/height alone, before any attempt
    to actually decode that much pixel data (verified directly against
    the installed Pillow). Lets the bomb-guard tests run instantly
    instead of allocating real gigabyte-sized image buffers.
    """
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    idat = zlib.compress(b"\x00" * 10)
    return (
        _PNG_SIGNATURE
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


# --- WAV fixtures ---------------------------------------------------------

_STREAMING_PLACEHOLDER_SIZE = 0xFFFFFFFF


def _fmt_chunk(sample_rate: int = 8000, channels: int = 1, bits_per_sample: int = 16) -> bytes:
    bytes_per_frame = channels * (bits_per_sample // 8)
    byte_rate = sample_rate * bytes_per_frame
    payload = struct.pack(
        "<HHIIHH", 1, channels, sample_rate, byte_rate, bytes_per_frame, bits_per_sample
    )
    return _chunk(b"fmt ", payload)


def _data_chunk(payload: bytes, declared_size: int | None = None) -> bytes:
    size = len(payload) if declared_size is None else declared_size
    chunk = b"data" + struct.pack("<I", size) + payload
    if len(payload) % 2:
        chunk += b"\x00"
    return chunk


def _chunk(chunk_id: bytes, payload: bytes) -> bytes:
    data = chunk_id + struct.pack("<I", len(payload)) + payload
    if len(payload) % 2:
        data += b"\x00"
    return data


def _wav_bytes(*chunks: bytes) -> bytes:
    body = b"".join(chunks)
    return b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body


def _silence(num_frames: int, *, channels: int = 1, bits_per_sample: int = 16) -> bytes:
    return b"\x00" * (num_frames * channels * (bits_per_sample // 8))


def _valid_wav(
    *,
    sample_rate: int = 8000,
    channels: int = 1,
    bits_per_sample: int = 16,
    num_frames: int = 8000,
    extra_before: bytes = b"",
    extra_after: bytes = b"",
) -> bytes:
    payload = _silence(num_frames, channels=channels, bits_per_sample=bits_per_sample)
    return _wav_bytes(
        extra_before,
        _fmt_chunk(sample_rate, channels, bits_per_sample),
        _data_chunk(payload),
        extra_after,
    )


# --- validate_image ---------------------------------------------------------


def test_validate_image_accepts_a_valid_png(tmp_path: Path) -> None:
    path = tmp_path / "page.png"
    path.write_bytes(_png_bytes())
    validate_image(path)  # does not raise


def test_validate_image_accepts_a_valid_jpeg(tmp_path: Path) -> None:
    path = tmp_path / "page.jpg"
    path.write_bytes(_jpeg_bytes())
    validate_image(path)  # does not raise


def test_validate_image_rejects_wrong_magic_bytes(tmp_path: Path) -> None:
    path = tmp_path / "page.png"
    path.write_bytes(b"RIFF" + b"\x00" * 20)
    with pytest.raises(InputValidationError):
        validate_image(path)


def test_validate_image_rejects_file_over_size_limit(tmp_path: Path) -> None:
    path = tmp_path / "page.png"
    path.write_bytes(_png_bytes() + b"\x00" * (IMAGE_MAX_BYTES + 1))
    with pytest.raises(InputValidationError, match="limit"):
        validate_image(path)


def test_validate_image_oversized_but_also_truncated_file_fails_on_size_not_corruption(
    tmp_path: Path,
) -> None:
    truncated = _png_bytes()[:20]  # valid signature, body cut short (also undecodable)
    path = tmp_path / "page.png"
    path.write_bytes(truncated + b"\x00" * (IMAGE_MAX_BYTES + 1))
    with pytest.raises(InputValidationError, match="limit"):
        validate_image(path)


def test_validate_image_rejects_truncated_png_within_size_limit(tmp_path: Path) -> None:
    path = tmp_path / "page.png"
    path.write_bytes(_png_bytes()[:20])
    with pytest.raises(InputValidationError, match="corrupt"):
        validate_image(path)


def test_validate_image_checks_size_via_stat_before_reading_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "page.png"
    path.write_bytes(_png_bytes() + b"\x00" * (IMAGE_MAX_BYTES + 1))

    def _fail_if_called(self: Path) -> bytes:
        raise AssertionError("read_bytes() must not be called once stat() shows it's too big")

    monkeypatch.setattr(Path, "read_bytes", _fail_if_called)

    with pytest.raises(InputValidationError, match="limit"):
        validate_image(path)


def test_validate_image_rejects_a_decompression_bomb_warning_sized_image(tmp_path: Path) -> None:
    # Just above Pillow's MAX_IMAGE_PIXELS (89_478_485) but below its
    # hard-error threshold -- Pillow only warns here, not raises, by
    # default; this module must escalate that warning to a rejection.
    path = tmp_path / "page.png"
    path.write_bytes(_bomb_png_bytes(10000, 9000))
    with pytest.raises(InputValidationError, match="corrupt"):
        validate_image(path)


def test_validate_image_rejects_a_decompression_bomb_error_sized_image(tmp_path: Path) -> None:
    # Well above the 2x hard-error threshold -- Pillow raises
    # DecompressionBombError directly (not an OSError subclass).
    path = tmp_path / "page.png"
    path.write_bytes(_bomb_png_bytes(20000, 20000))
    with pytest.raises(InputValidationError, match="corrupt"):
        validate_image(path)


def test_detect_image_mime_type_returns_png_or_jpeg() -> None:
    assert detect_image_mime_type(_png_bytes()) == "image/png"
    assert detect_image_mime_type(_jpeg_bytes()) == "image/jpeg"


def test_detect_image_mime_type_raises_on_unrecognized_bytes() -> None:
    with pytest.raises(InputValidationError):
        detect_image_mime_type(b"not an image")


# --- validate_audio: happy path and magic bytes/size -----------------------


def test_validate_audio_accepts_a_valid_wav(tmp_path: Path) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_valid_wav(sample_rate=8000, num_frames=8000))
    info = validate_audio(path)
    assert info.sample_rate == 8000
    assert info.channels == 1
    assert info.bits_per_sample == 16
    assert info.duration_s == pytest.approx(1.0)


def test_validate_audio_rejects_wrong_magic_bytes(tmp_path: Path) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_png_bytes())
    with pytest.raises(InputValidationError):
        validate_audio(path)


def test_validate_audio_rejects_file_over_size_limit(tmp_path: Path) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_valid_wav() + b"\x00" * (AUDIO_MAX_BYTES + 1))
    with pytest.raises(InputValidationError, match="limit"):
        validate_audio(path)


def test_validate_audio_oversized_but_also_corrupt_file_fails_on_size_not_corruption(
    tmp_path: Path,
) -> None:
    # fmt chunk truncated (corrupt) AND padded past the size limit.
    broken = _wav_bytes(_fmt_chunk()[:10])
    path = tmp_path / "question.wav"
    path.write_bytes(broken + b"\x00" * (AUDIO_MAX_BYTES + 1))
    with pytest.raises(InputValidationError, match="limit"):
        validate_audio(path)


# --- validate_audio: structural corruption ---------------------------------


def test_validate_audio_rejects_data_with_no_fmt_chunk(tmp_path: Path) -> None:
    payload = _silence(8000)
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(_data_chunk(payload)))
    with pytest.raises(InputValidationError):
        validate_audio(path)


def test_validate_audio_rejects_data_with_no_data_chunk(tmp_path: Path) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(_fmt_chunk()))
    with pytest.raises(InputValidationError, match="missing data chunk"):
        validate_audio(path)


def test_validate_audio_rejects_truncated_chunk_header_pointing_past_eof(tmp_path: Path) -> None:
    truncated_fmt = _fmt_chunk()[:10]  # header + partial payload only
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(truncated_fmt, _data_chunk(_silence(8000))))
    with pytest.raises(InputValidationError):
        validate_audio(path)


@pytest.mark.parametrize("sample_rate,channels", [(0, 1), (8000, 0)])
def test_validate_audio_rejects_invalid_fmt_parameters(
    tmp_path: Path, sample_rate: int, channels: int
) -> None:
    payload = _silence(8000)
    fmt = _fmt_chunk(sample_rate=sample_rate, channels=channels, bits_per_sample=16)
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(fmt, _data_chunk(payload)))
    with pytest.raises(InputValidationError):
        validate_audio(path)


def test_validate_audio_checks_size_via_stat_before_reading_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_valid_wav() + b"\x00" * (AUDIO_MAX_BYTES + 1))

    def _fail_if_called(self: Path) -> bytes:
        raise AssertionError("read_bytes() must not be called once stat() shows it's too big")

    monkeypatch.setattr(Path, "read_bytes", _fail_if_called)

    with pytest.raises(InputValidationError, match="limit"):
        validate_audio(path)


def test_validate_audio_rejects_non_pcm_format_tag(tmp_path: Path) -> None:
    payload = _silence(8000)
    fmt = _chunk(
        b"fmt ",
        struct.pack("<HHIIHH", 3, 1, 8000, 16000, 2, 16),  # tag 3 = IEEE float, not PCM
    )
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(fmt, _data_chunk(payload)))
    with pytest.raises(InputValidationError, match="PCM"):
        validate_audio(path)


@pytest.mark.parametrize("bits_per_sample", [0, 4, 12, 20])
def test_validate_audio_rejects_unsupported_bits_per_sample(
    tmp_path: Path, bits_per_sample: int
) -> None:
    payload = _silence(8000)
    block_align = max(bits_per_sample // 8, 1)
    fmt = _chunk(
        b"fmt ",
        struct.pack("<HHIIHH", 1, 1, 8000, 8000 * block_align, block_align, bits_per_sample),
    )
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(fmt, _data_chunk(payload)))
    with pytest.raises(InputValidationError, match="bits_per_sample"):
        validate_audio(path)


def test_validate_audio_rejects_fmt_chunk_declared_smaller_than_16_bytes(tmp_path: Path) -> None:
    # A short, but structurally well-formed, fmt chunk (declares only
    # 8 bytes) followed immediately by a real data chunk -- without
    # checking the *declared* chunk size, struct.unpack_from would
    # happily read 16 bytes starting at this chunk's payload, silently
    # consuming the data chunk's own header bytes as if they were fmt
    # fields, instead of being rejected as corrupt.
    short_fmt = _chunk(b"fmt ", struct.pack("<HHII", 1, 1, 8000, 16000))
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(short_fmt, _data_chunk(_silence(8000))))
    with pytest.raises(InputValidationError, match="minimum PCM format size"):
        validate_audio(path)


def test_validate_audio_rejects_block_align_inconsistent_with_fmt_fields(tmp_path: Path) -> None:
    payload = _silence(8000)
    fmt = _chunk(
        b"fmt ",
        struct.pack("<HHIIHH", 1, 1, 8000, 16000, 4, 16),  # block_align should be 2, not 4
    )
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(fmt, _data_chunk(payload)))
    with pytest.raises(InputValidationError, match="block_align"):
        validate_audio(path)


def test_validate_audio_rejects_byte_rate_inconsistent_with_fmt_fields(tmp_path: Path) -> None:
    payload = _silence(8000)
    fmt = _chunk(
        b"fmt ",
        struct.pack("<HHIIHH", 1, 1, 8000, 999, 2, 16),  # byte_rate should be 16000, not 999
    )
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(fmt, _data_chunk(payload)))
    with pytest.raises(InputValidationError, match="byte_rate"):
        validate_audio(path)


def test_validate_audio_rejects_empty_data_payload(tmp_path: Path) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(_fmt_chunk(), _data_chunk(b"")))
    with pytest.raises(InputValidationError, match="empty"):
        validate_audio(path)


def test_validate_audio_rejects_payload_not_aligned_to_frame_size(tmp_path: Path) -> None:
    # 16-bit mono -> 2 bytes/frame; one extra byte breaks alignment.
    payload = _silence(8000) + b"\x00"
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(_fmt_chunk(), _data_chunk(payload)))
    with pytest.raises(InputValidationError, match="whole number of frames"):
        validate_audio(path)


# --- validate_audio: the documented WAV-duration gotcha ---------------------


def test_validate_audio_computes_duration_from_actual_bytes_not_declared_placeholder_size(
    tmp_path: Path,
) -> None:
    payload = _silence(8000, channels=1, bits_per_sample=16)  # exactly 1.0s @ 8000Hz
    path = tmp_path / "question.wav"
    path.write_bytes(
        _wav_bytes(_fmt_chunk(), _data_chunk(payload, declared_size=_STREAMING_PLACEHOLDER_SIZE))
    )
    info = validate_audio(path)
    assert info.duration_s == pytest.approx(1.0)


def test_validate_audio_rejects_ordinary_declared_size_that_exceeds_available_bytes(
    tmp_path: Path,
) -> None:
    payload = _silence(8000)
    path = tmp_path / "question.wav"
    path.write_bytes(
        _wav_bytes(_fmt_chunk(), _data_chunk(payload, declared_size=len(payload) + 1_000_000))
    )
    with pytest.raises(InputValidationError, match="exceeds"):
        validate_audio(path)


def test_validate_audio_prefers_declared_size_over_remaining_bytes_when_it_is_valid_and_smaller(
    tmp_path: Path,
) -> None:
    payload = _silence(8000)  # 1.0s
    trailing = _chunk(b"LIST", b"INFOsomejunkafterdata!!")
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(_fmt_chunk(), _data_chunk(payload), trailing))
    info = validate_audio(path)
    assert info.duration_s == pytest.approx(1.0)


def test_validate_audio_handles_extra_chunk_before_data_chunk(tmp_path: Path) -> None:
    payload = _silence(8000)
    fact = _chunk(b"fact", b"\x00\x00\x00\x00")
    path = tmp_path / "question.wav"
    path.write_bytes(_wav_bytes(fact, _fmt_chunk(), _data_chunk(payload)))
    info = validate_audio(path)
    assert info.duration_s == pytest.approx(1.0)


# --- validate_audio: duration limit -----------------------------------------


def test_validate_audio_rejects_clip_longer_than_30_seconds(tmp_path: Path) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_valid_wav(sample_rate=8000, num_frames=8000 * 31))
    with pytest.raises(InputValidationError, match="limit"):
        validate_audio(path)


def test_validate_audio_accepts_clip_exactly_at_the_30_second_boundary(tmp_path: Path) -> None:
    path = tmp_path / "question.wav"
    path.write_bytes(_valid_wav(sample_rate=8000, num_frames=int(8000 * AUDIO_MAX_DURATION_S)))
    info = validate_audio(path)
    assert info.duration_s == pytest.approx(AUDIO_MAX_DURATION_S)


# --- validate_thread_id -----------------------------------------------------


@pytest.mark.parametrize("thread_id", ["a", "student-a", "a" * 40, "student-b-2"])
def test_validate_thread_id_accepts_valid_patterns(thread_id: str) -> None:
    validate_thread_id(thread_id)  # does not raise


@pytest.mark.parametrize(
    "thread_id",
    ["", "Student-A", "student_a", "a" * 41, "student a", "student/a", "../etc"],
)
def test_validate_thread_id_rejects_invalid_patterns(thread_id: str) -> None:
    with pytest.raises(InputValidationError):
        validate_thread_id(thread_id)


def test_validate_thread_id_error_message_never_includes_the_rejected_value() -> None:
    secret_looking_id = "DROP TABLE users; --"
    with pytest.raises(InputValidationError) as exc_info:
        validate_thread_id(secret_looking_id)
    assert secret_looking_id not in str(exc_info.value)


# --- resolve_within_storage_root ---------------------------------------------


def test_resolve_within_storage_root_accepts_a_path_inside_the_root(tmp_path: Path) -> None:
    root = tmp_path / "demo"
    root.mkdir()
    target = root / "outputs" / "a.wav"
    resolved = resolve_within_storage_root(target, root)
    assert resolved == target.resolve()


def test_resolve_within_storage_root_rejects_parent_traversal(tmp_path: Path) -> None:
    root = tmp_path / "demo"
    root.mkdir()
    with pytest.raises(InputValidationError):
        resolve_within_storage_root(root / ".." / "secret.txt", root)


def test_resolve_within_storage_root_rejects_an_absolute_path_outside_the_root(
    tmp_path: Path,
) -> None:
    root = tmp_path / "demo"
    root.mkdir()
    outside = tmp_path / "private" / "secret.txt"
    with pytest.raises(InputValidationError):
        resolve_within_storage_root(outside, root)


def test_resolve_within_storage_root_accepts_a_dotdot_path_that_still_resolves_inside_the_root(
    tmp_path: Path,
) -> None:
    root = tmp_path / "demo"
    (root / "sub").mkdir(parents=True)
    path = root / "sub" / ".." / "file.txt"
    resolved = resolve_within_storage_root(path, root)
    assert resolved == (root / "file.txt").resolve()


def test_resolve_within_storage_root_works_for_a_path_that_does_not_exist_yet(
    tmp_path: Path,
) -> None:
    root = tmp_path / "demo"
    root.mkdir()
    resolved = resolve_within_storage_root(root / "outputs" / "new.wav", root)
    assert not resolved.exists()
    assert resolved.is_relative_to(root.resolve())


def test_resolve_within_storage_root_rejects_a_sibling_directory_sharing_a_name_prefix(
    tmp_path: Path,
) -> None:
    root = tmp_path / "demo"
    root.mkdir()
    sibling = tmp_path / "demo_evil"
    sibling.mkdir()
    with pytest.raises(InputValidationError):
        resolve_within_storage_root(sibling / "x.wav", root)


def test_resolve_within_storage_root_rejects_a_symlink_that_escapes_the_root(
    tmp_path: Path,
) -> None:
    root = tmp_path / "demo"
    root.mkdir()
    outside = tmp_path / "private"
    outside.mkdir()
    (outside / "secret.wav").write_bytes(b"x")
    link = root / "escape.wav"
    try:
        link.symlink_to(outside / "secret.wav")
    except OSError:
        pytest.skip("creating symlinks requires elevated privileges on this platform")
    with pytest.raises(InputValidationError):
        resolve_within_storage_root(link, root)
