import pytest

from objectselector.errors import TruncatedDataError
from objectselector.formats.binary import ByteReader


def test_reads_little_endian_values_in_sequence() -> None:
    reader = ByteReader(bytes([0x01, 0x34, 0x12, 0xFE, 0xFF, 0x78, 0x56, 0x34, 0x12]))
    assert reader.read_uint8() == 1
    assert reader.read_uint16() == 0x1234
    assert reader.read_int16() == -2
    assert reader.read_uint32() == 0x12345678
    assert reader.remaining == 0


def test_reads_null_terminated_text() -> None:
    reader = ByteReader(b"abc\x00d")
    assert reader.read_null_terminated() == b"abc"
    assert reader.read_bytes(1) == b"d"


def test_peeking_leaves_position() -> None:
    reader = ByteReader(b"\xff\xff")
    assert reader.peek_uint16() == 0xFFFF
    assert reader.peek_uint8() == 0xFF
    assert reader.position == 0


@pytest.mark.parametrize("size", [3, -1])
def test_reading_past_the_end_raises(size: int) -> None:
    with pytest.raises(TruncatedDataError):
        ByteReader(b"ab").read_bytes(size)


def test_missing_terminator_raises() -> None:
    with pytest.raises(TruncatedDataError):
        ByteReader(b"abc").read_null_terminated()
