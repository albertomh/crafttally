from io import BytesIO

import pytest

from dj_craft_tally._media import sniff_content_type


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"\x89PNG\r\n\x1a\nmore", "image/png"),
        (b"\xff\xd8\xffmore", "image/jpeg"),
        (b"GIF87amore", "image/gif"),
        (b"GIF89amore", "image/gif"),
        (b"RIFF1234WEBPmore", "image/webp"),
        (b"%PDF-1.7", "application/pdf"),
        (b"", ""),
        (b"\x89PNG\r\n\x1a", ""),
        (b"\xff\xd8", ""),
        (b"GIF89", ""),
        (b"RIFF1234WEB", ""),
        (b"RIFF1234WAVE", ""),
        (b"NOPE1234WEBP", ""),
        (b"%PDF", ""),
        (b"unknown", ""),
    ],
)
def test_sniff_content_type(data, expected):
    stream = BytesIO(data)
    stream.seek(min(2, len(data)))
    position = stream.tell()
    assert sniff_content_type(stream) == expected
    assert stream.tell() == position


def test_sniff_restores_position_on_read_error():
    class BrokenStream(BytesIO):
        def read(self, size=-1):
            message = "read failed"
            raise OSError(message)

    stream = BrokenStream(b"abcdef")
    position = 3
    stream.seek(position)
    with pytest.raises(OSError, match="read failed"):
        sniff_content_type(stream)
    assert stream.tell() == position


def test_sniff_reads_only_the_header():
    header_size = 16

    class HeaderStream(BytesIO):
        def read(self, size=-1):
            assert size == header_size
            return super().read(size)

    stream = HeaderStream(b"\x89PNG\r\n\x1a\n" + b"x" * 100)
    assert sniff_content_type(stream) == "image/png"
    assert stream.tell() == 0
