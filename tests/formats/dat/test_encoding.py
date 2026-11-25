import pytest

from objectselector.errors import CorruptChunkError, UnknownEncodingError
from objectselector.formats.dat.encoding import ChunkEncoding, decode_chunk, decode_repeat, decode_rle


def rotate_left(value: int, shift: int) -> int:
    return ((value << shift) | (value >> (8 - shift))) & 0xFF


def encode_rotate(data: bytes) -> bytes:
    shift = 1
    output = bytearray()
    for value in data:
        output.append(rotate_left(value, shift))
        shift = (shift + 2) % 8
    return bytes(output)


def test_plain_chunk_is_unchanged() -> None:
    assert decode_chunk(ChunkEncoding.NONE, b"abc") == b"abc"


def test_rle_expands_literals_and_repeats() -> None:
    assert decode_rle(bytes([0x02]) + b"abc" + bytes([0xFE]) + b"x") == b"abcxxx"


def test_repeat_copies_from_earlier_output() -> None:
    copy_three_from_three_back = ((32 - 3) << 3) | 2
    payload = bytes([0xFF, ord("a"), 0xFF, ord("b"), 0xFF, ord("c"), copy_three_from_three_back])
    assert decode_repeat(payload) == b"abcabc"


def test_rle_compressed_chains_both_steps() -> None:
    copy_two_from_two_back = ((32 - 2) << 3) | 1
    rle_payload = bytes([0x04, 0xFF, ord("a"), 0xFF, ord("b"), copy_two_from_two_back])
    assert decode_chunk(ChunkEncoding.RLE_COMPRESSED, rle_payload) == b"abab"


def test_rotate_round_trips() -> None:
    data = bytes(range(40))
    assert decode_chunk(ChunkEncoding.ROTATE, encode_rotate(data)) == data


def test_unknown_encoding_raises() -> None:
    with pytest.raises(UnknownEncodingError):
        decode_chunk(9, b"")


@pytest.mark.parametrize("payload", [bytes([0xFE]), bytes([0x05, 0x01])])
def test_truncated_rle_raises(payload: bytes) -> None:
    with pytest.raises(CorruptChunkError):
        decode_rle(payload)


@pytest.mark.parametrize("payload", [bytes([0xFF]), bytes([0x00]), bytes([0xFF, 0x61, ((32 - 1) << 3) | 1])])
def test_bad_repeat_raises(payload: bytes) -> None:
    with pytest.raises(CorruptChunkError):
        decode_repeat(payload)
