from typing import Final

import numpy as np

FNV_OFFSET: Final = 0xCBF29CE484222325
FNV_PRIME: Final = 0x00000100000001B3
WORD_SIZE: Final = 8
WORD_MASK: Final = (1 << 64) - 1


def fnv1a_words(data: bytes) -> bytes:
    """OpenRCT2's park checksum: FNV-1a over little-endian 64-bit words, with a zero-padded final word."""
    full_length = len(data) - len(data) % WORD_SIZE
    words = np.frombuffer(data[:full_length], dtype="<u8").tolist()
    remainder = data[full_length:]
    if remainder:
        words.append(int.from_bytes(remainder, "little"))
    value = FNV_OFFSET
    for word in words:
        value = ((value ^ word) * FNV_PRIME) & WORD_MASK
    return value.to_bytes(WORD_SIZE, "little")
