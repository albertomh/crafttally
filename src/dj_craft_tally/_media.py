"""Internal helpers for identifying uploaded media."""

from typing import BinaryIO


def sniff_content_type(file: BinaryIO) -> str:
    """Identify supported file signatures, preserving the stream position.

    Return an empty string for unknown formats. This is not file validation.
    """
    position = file.tell()
    try:
        file.seek(0)
        header = file.read(16)
    finally:
        file.seek(position)

    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return "image/webp"
    if header.startswith(b"%PDF-"):
        return "application/pdf"
    return ""
