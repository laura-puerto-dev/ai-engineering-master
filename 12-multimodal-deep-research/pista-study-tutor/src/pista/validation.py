"""Untrusted-input validation (brief, section 6.3).

File type is checked by magic bytes, never by extension. Size and
duration limits are this project's own policy, stricter than the
provider's technical ceiling (feasibility.md section 4).

WAV duration must never trust a declared chunk size blindly: the
`data` subchunk's size field can be the streaming placeholder
`0xFFFFFFFF` (confirmed present in this project's own synthesized
audio, feasibility.md section 5). The fallback to "use the remaining
bytes in the file" is applied only for that exact, documented
placeholder value — any other declared size that doesn't fit the file
is treated as corruption, not silently recovered from, so a genuinely
broken file is never mistaken for the one known, benign quirk.
"""

from __future__ import annotations

import io
import re
import struct
import warnings
from pathlib import Path
from typing import Literal, NamedTuple

from PIL import Image

IMAGE_MAX_BYTES = 10 * 1024 * 1024
AUDIO_MAX_BYTES = 5 * 1024 * 1024
AUDIO_MAX_DURATION_S = 30.0
THREAD_ID_PATTERN = re.compile(r"^[a-z0-9-]{1,40}$")

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPEG_MAGIC = b"\xff\xd8\xff"
_RIFF_HEADER_SIZE = 12
_CHUNK_HEADER_SIZE = 8
_FMT_CHUNK_FORMAT = "<HHIIHH"  # tag, channels, sample_rate, byte_rate, block_align, bits
_FMT_CHUNK_MIN_SIZE = 16
_PCM_FORMAT_TAG = 1
_ADMITTED_BITS_PER_SAMPLE = frozenset({8, 16, 24, 32})
_STREAMING_PLACEHOLDER_SIZE = 0xFFFFFFFF


class InputValidationError(Exception):
    """Raised for any untrusted-input failure this module checks: wrong
    magic bytes, over-size, corrupt/unparsable structure, over-duration,
    an invalid thread_id, or a path escaping the storage root. Message
    text is safe to surface (no file contents, no full private-data
    paths) but stays internal/English; a future caller is responsible
    for any parent-facing Spanish wording.
    """


class AudioInfo(NamedTuple):
    sample_rate: int
    channels: int
    bits_per_sample: int
    duration_s: float


def detect_image_mime_type(data: bytes) -> Literal["image/png", "image/jpeg"]:
    if data.startswith(_PNG_MAGIC):
        return "image/png"
    if data.startswith(_JPEG_MAGIC):
        return "image/jpeg"
    raise InputValidationError("unsupported image format: expected PNG or JPEG magic bytes")


def validate_image(path: Path) -> None:
    # Check the size on disk before loading the whole file into memory --
    # an oversized file is rejected without ever reading its contents.
    if path.stat().st_size > IMAGE_MAX_BYTES:
        raise InputValidationError(f"image file exceeds the {IMAGE_MAX_BYTES}-byte limit")
    data = path.read_bytes()
    detect_image_mime_type(data)
    if len(data) > IMAGE_MAX_BYTES:
        raise InputValidationError(f"image file exceeds the {IMAGE_MAX_BYTES}-byte limit")
    try:
        # Pillow's decompression-bomb guard can either raise
        # DecompressionBombError directly or merely warn
        # (DecompressionBombWarning) depending on how far over
        # MAX_IMAGE_PIXELS the declared dimensions are -- verified
        # directly against the installed Pillow (13.0.0) that both
        # fire at Image.open() time, before .load(). Escalating the
        # warning to an exception here means either case is rejected
        # the same way, instead of the warning path silently proceeding
        # to decode an oversized image.
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                image.load()
    except (OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise InputValidationError("corrupt or unreadable image file") from exc


def validate_audio(path: Path) -> AudioInfo:
    if path.stat().st_size > AUDIO_MAX_BYTES:
        raise InputValidationError(f"audio file exceeds the {AUDIO_MAX_BYTES}-byte limit")
    data = path.read_bytes()
    if len(data) < _RIFF_HEADER_SIZE or data[0:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise InputValidationError("unsupported audio format: expected a WAV file")
    if len(data) > AUDIO_MAX_BYTES:
        raise InputValidationError(f"audio file exceeds the {AUDIO_MAX_BYTES}-byte limit")

    sample_rate, channels, bits_per_sample, data_payload_start, declared_data_size = (
        _walk_wav_chunks(data)
    )
    if sample_rate <= 0 or channels <= 0:
        raise InputValidationError("corrupt WAV: invalid fmt chunk parameters")

    remaining = len(data) - data_payload_start
    if declared_data_size == _STREAMING_PLACEHOLDER_SIZE:
        # The one documented, confirmed quirk (feasibility.md section 5):
        # the provider's streaming output leaves this field as a
        # placeholder. This is the only case where the declared size is
        # not trusted.
        real_data_size = remaining
    elif declared_data_size > remaining:
        raise InputValidationError("corrupt WAV: data chunk size exceeds the file's actual size")
    else:
        real_data_size = declared_data_size

    if real_data_size <= 0:
        raise InputValidationError("corrupt WAV: empty audio payload")

    bytes_per_frame = channels * (bits_per_sample // 8)
    if bytes_per_frame <= 0:
        raise InputValidationError("corrupt WAV: invalid frame size")
    if real_data_size % bytes_per_frame != 0:
        raise InputValidationError("corrupt WAV: payload size is not a whole number of frames")

    duration_s = real_data_size / (sample_rate * bytes_per_frame)
    if duration_s > AUDIO_MAX_DURATION_S:
        raise InputValidationError(
            f"audio duration {duration_s:.1f}s exceeds the {AUDIO_MAX_DURATION_S}s limit"
        )

    return AudioInfo(
        sample_rate=sample_rate,
        channels=channels,
        bits_per_sample=bits_per_sample,
        duration_s=duration_s,
    )


def _walk_wav_chunks(data: bytes) -> tuple[int, int, int, int, int]:
    """Walk RIFF chunks from the one true source of structure: the chunk
    headers themselves, never a fixed byte offset (a WAV file can carry
    arbitrary chunks, e.g. `fact`/`LIST`, before `data`).

    Returns (sample_rate, channels, bits_per_sample, data_payload_start,
    declared_data_size). Every other chunk's declared size is trusted
    only to navigate to the next chunk, never to compute duration — only
    `data`'s declared size is subject to the placeholder check in
    validate_audio.
    """
    offset = _RIFF_HEADER_SIZE
    sample_rate: int | None = None
    channels: int | None = None
    bits_per_sample: int | None = None

    while offset + _CHUNK_HEADER_SIZE <= len(data):
        chunk_id = data[offset : offset + 4]
        try:
            (chunk_size,) = struct.unpack_from("<I", data, offset + 4)
        except struct.error as exc:
            raise InputValidationError("corrupt WAV: truncated chunk header") from exc
        payload_start = offset + _CHUNK_HEADER_SIZE

        if chunk_id == b"fmt ":
            # Check the chunk's *declared* size, not just whether the
            # buffer happens to have enough trailing bytes -- otherwise
            # a truncated fmt chunk (declared < 16 bytes) would silently
            # read into the next chunk's bytes as if they were its own
            # fields, instead of being rejected as corrupt.
            if chunk_size < _FMT_CHUNK_MIN_SIZE:
                raise InputValidationError(
                    "corrupt WAV: fmt chunk smaller than the minimum PCM format size"
                )
            try:
                tag, channels, sample_rate, byte_rate, block_align, bits_per_sample = (
                    struct.unpack_from(_FMT_CHUNK_FORMAT, data, payload_start)
                )
            except struct.error as exc:
                raise InputValidationError("corrupt WAV: truncated fmt chunk") from exc
            if tag != _PCM_FORMAT_TAG:
                raise InputValidationError(f"unsupported WAV format: expected PCM, got tag={tag}")
            if bits_per_sample not in _ADMITTED_BITS_PER_SAMPLE:
                raise InputValidationError(
                    f"unsupported WAV format: bits_per_sample={bits_per_sample}"
                )
            expected_block_align = channels * (bits_per_sample // 8)
            if block_align != expected_block_align:
                raise InputValidationError(
                    "corrupt WAV: block_align is inconsistent with channels/bits_per_sample"
                )
            if byte_rate != sample_rate * expected_block_align:
                raise InputValidationError(
                    "corrupt WAV: byte_rate is inconsistent with sample_rate/block_align"
                )
        elif chunk_id == b"data":
            if sample_rate is None or channels is None or bits_per_sample is None:
                raise InputValidationError("corrupt WAV: data chunk appears before fmt chunk")
            return sample_rate, channels, bits_per_sample, payload_start, chunk_size

        offset = payload_start + chunk_size + (chunk_size % 2)
        if offset <= payload_start and chunk_size != 0:
            raise InputValidationError("corrupt WAV: chunk size overflow")

    raise InputValidationError("corrupt WAV: missing data chunk")


def validate_thread_id(thread_id: str) -> None:
    # The value itself is never included in the message -- it may carry
    # attacker-controlled content that would otherwise get reflected
    # into logs or error output verbatim.
    if not THREAD_ID_PATTERN.fullmatch(thread_id):
        raise InputValidationError(
            f"invalid thread_id: does not match the required pattern {THREAD_ID_PATTERN.pattern!r}"
        )


def resolve_within_storage_root(path: Path, storage_root: Path) -> Path:
    resolved_root = storage_root.resolve()
    resolved_path = path.resolve()
    if not resolved_path.is_relative_to(resolved_root):
        raise InputValidationError("path escapes the configured storage root")
    return resolved_path
