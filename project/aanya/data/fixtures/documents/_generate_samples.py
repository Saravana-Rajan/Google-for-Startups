"""Generate synthetic KYC document fixtures for the Day-1 verifier tests.

Produces two clearly-labelled SAMPLE images at fixed paths:

  * ``sample_aadhar.png`` - looks Aadhar-shaped but bears a giant red
    "SAMPLE - NOT A REAL AADHAR" watermark and uses an obviously fake
    name and number. Safe to commit.
  * ``sample_pan.png``    - looks PAN-shaped but with the same SAMPLE
    watermark.

Real Aadhar / PAN images are not committed - both for privacy and
because Indian law restricts circulation of others' UIDAI artefacts.

If Pillow is installed the script renders pretty bitmaps. Otherwise it
falls back to a stdlib-only PNG generator (zlib + struct) that emits
small but well-formed PNGs with a literal "SAMPLE" caption baked into
the filename and the IDAT chunk's tEXt block. The file is small enough
to commit either way.

Usage::

    python -m data.fixtures.documents._generate_samples
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent

# The ASCII text we want associated with each image. Used as the tEXt
# chunk in the stdlib path and as overlay strokes in the Pillow path.
_AADHAR_LINES = [
    "SAMPLE - NOT A REAL AADHAR",
    "GOVERNMENT OF INDIA",
    "Name: SAMPLE USER",
    "DOB: 01/01/1990",
    "Gender: Male",
    "Aadhaar: XXXX XXXX 0000",
    "Address: Sample Street, Sample City",
]

_PAN_LINES = [
    "SAMPLE - NOT A REAL PAN",
    "INCOME TAX DEPARTMENT",
    "GOVT. OF INDIA",
    "Name: SAMPLE USER",
    "Father's Name: SAMPLE PARENT",
    "Date of Birth: 01/01/1990",
    "Permanent Account Number: XXXXX0000X",
]


# ---------------------------------------------------------------------------
# Pillow path (preferred when available)
# ---------------------------------------------------------------------------


def _try_render_with_pillow(path: Path, lines: list[str]) -> bool:
    """Render a labelled SAMPLE image using Pillow.

    Args:
        path: Output path.
        lines: Text lines to render. The first line is treated as the
            big red SAMPLE watermark; the rest are smaller body text.

    Returns:
        True if Pillow was available and the render succeeded; False if
        Pillow is not installed (caller should use the stdlib fallback).
    """
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]
    except ImportError:
        return False

    width, height = 800, 500
    img = Image.new("RGB", (width, height), color=(245, 240, 225))
    draw = ImageDraw.Draw(img)

    # Try to use a default truetype font, fall back to bitmap default.
    try:
        watermark_font = ImageFont.truetype("arial.ttf", 36)
        body_font = ImageFont.truetype("arial.ttf", 22)
    except (OSError, IOError):
        watermark_font = ImageFont.load_default()
        body_font = ImageFont.load_default()

    # Border so it visually reads as a card.
    draw.rectangle([(10, 10), (width - 10, height - 10)], outline=(60, 60, 60), width=3)

    # Big red SAMPLE watermark across the top.
    draw.text((30, 30), lines[0], fill=(200, 0, 0), font=watermark_font)

    # Body lines underneath.
    y = 110
    for line in lines[1:]:
        draw.text((40, y), line, fill=(20, 20, 20), font=body_font)
        y += 38

    # Diagonal SAMPLE stamp across the middle for unmistakable labelling.
    draw.text(
        (width // 2 - 200, height // 2 + 40),
        "SAMPLE - DO NOT USE",
        fill=(200, 0, 0, 128),
        font=watermark_font,
    )

    img.save(path, format="PNG")
    return True


# ---------------------------------------------------------------------------
# Stdlib fallback - tiny well-formed PNG with embedded SAMPLE tEXt chunk
# ---------------------------------------------------------------------------


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    """Wrap ``data`` in a PNG chunk with the correct length + CRC."""
    length = struct.pack(">I", len(data))
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return length + chunk_type + data + struct.pack(">I", crc)


def _render_stdlib_png(path: Path, lines: list[str]) -> None:
    """Emit a small well-formed PNG with the SAMPLE label as a tEXt chunk.

    The pixel data is a uniform light-beige rectangle - the
    distinguishing fact that this is a SAMPLE image lives in the
    embedded ``tEXt`` metadata and in the filename. This is sufficient
    for CI fixtures (the test never visually parses the bytes; the
    Gemini integration test is skipped by default).

    Args:
        path: Output PNG path.
        lines: Text lines associated with this image. Joined and stored
            as a ``Description`` tEXt chunk so any inspector can see the
            SAMPLE banner.
    """
    width, height = 320, 200

    # IHDR: 8-bit RGB.
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)

    # IDAT: raw scanlines, each prefixed with a filter byte (0 = None).
    # Light beige (245, 240, 225) for every pixel.
    pixel_row = b"\x00" + (b"\xf5\xf0\xe1" * width)
    raw = pixel_row * height
    idat_data = zlib.compress(raw, level=9)

    # tEXt chunk: keyword \0 text. Keyword "Description" is well known.
    text = " | ".join(lines).encode("latin-1", errors="replace")
    text_chunk_data = b"Description\x00" + text

    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"tEXt", text_chunk_data)
        + _png_chunk(b"IDAT", idat_data)
        + _png_chunk(b"IEND", b"")
    )
    path.write_bytes(png_bytes)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _render(path: Path, lines: list[str]) -> None:
    """Render ``lines`` into ``path``, preferring Pillow then stdlib."""
    if not _try_render_with_pillow(path, lines):
        _render_stdlib_png(path, lines)


def main() -> None:
    """Generate the two synthetic fixtures."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    targets = [
        (OUT_DIR / "sample_aadhar.png", _AADHAR_LINES),
        (OUT_DIR / "sample_pan.png", _PAN_LINES),
    ]
    for path, lines in targets:
        _render(path, lines)
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
