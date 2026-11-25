from enum import IntEnum
from typing import Final

from objectselector.errors import CorruptChunkError, UnknownEncodingError

RLE_REPEAT_FLAG: Final = 0x80
RLE_REPEAT_BASE: Final = 257
REPEAT_LITERAL_MARKER: Final = 0xFF
REPEAT_LENGTH_MASK: Final = 0x07
REPEAT_OFFSET_SHIFT: Final = 3
REPEAT_OFFSET_BIAS: Final = 32
ROTATE_START: Final = 1
ROTATE_STEP: Final = 2
BITS_PER_BYTE: Final = 8
BYTE_MASK: Final = 0xFF


class ChunkEncoding(IntEnum):
    """Compression used by a Sawyer chunk, the container of legacy RCT2 files."""

    NONE = 0
    RLE = 1
    RLE_COMPRESSED = 2
    ROTATE = 3


def decode_chunk(encoding: int, payload: bytes) -> bytes:
    match encoding:
        case ChunkEncoding.NONE:
            return payload
        case ChunkEncoding.RLE:
            return decode_rle(payload)
        case ChunkEncoding.RLE_COMPRESSED:
            return decode_repeat(decode_rle(payload))
        case ChunkEncoding.ROTATE:
            return decode_rotate(payload)
        case _:
            raise UnknownEncodingError(encoding)


def decode_rle(payload: bytes) -> bytes:
    """Expands runs: a code byte with the top bit set repeats the next byte, otherwise it prefixes literal bytes."""
    output = bytearray()
    position = 0
    while position < len(payload):
        code = payload[position]
        if code & RLE_REPEAT_FLAG:
            if position + 1 >= len(payload):
                raise CorruptChunkError(position)
            output.extend(payload[position + 1 : position + 2] * (RLE_REPEAT_BASE - code))
            position += 2
        else:
            length = code + 1
            if position + 1 + length > len(payload):
                raise CorruptChunkError(position)
            output.extend(payload[position + 1 : position + 1 + length])
            position += 1 + length
    return bytes(output)


def decode_repeat(payload: bytes) -> bytes:
    """Expands back-references: each code copies up to eight bytes from at most 32 bytes earlier in the output."""
    output = bytearray()
    position = 0
    while position < len(payload):
        code = payload[position]
        if code == REPEAT_LITERAL_MARKER:
            if position + 1 >= len(payload):
                raise CorruptChunkError(position)
            output.append(payload[position + 1])
            position += 2
            continue
        count = (code & REPEAT_LENGTH_MASK) + 1
        source = len(output) + (code >> REPEAT_OFFSET_SHIFT) - REPEAT_OFFSET_BIAS
        if source < 0 or source + count > len(output):
            raise CorruptChunkError(position)
        output.extend(output[source : source + count])
        position += 1
    return bytes(output)


def rotate_right(value: int, shift: int) -> int:
    return ((value >> shift) | (value << (BITS_PER_BYTE - shift))) & BYTE_MASK


def decode_rotate(payload: bytes) -> bytes:
    output = bytearray(len(payload))
    shift = ROTATE_START
    for position, value in enumerate(payload):
        output[position] = rotate_right(value, shift)
        shift = (shift + ROTATE_STEP) % BITS_PER_BYTE
    return bytes(output)
