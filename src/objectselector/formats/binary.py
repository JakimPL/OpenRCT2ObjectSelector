import struct
from typing import Final

from objectselector.errors import TruncatedDataError

UINT8: Final = struct.Struct("<B")
INT8: Final = struct.Struct("<b")
UINT16: Final = struct.Struct("<H")
INT16: Final = struct.Struct("<h")
UINT32: Final = struct.Struct("<I")
UINT64: Final = struct.Struct("<Q")
NULL_BYTE: Final = b"\x00"


class ByteReader:
    """Sequential little-endian reader over an in-memory buffer, used by every binary file format."""

    def __init__(self, data: bytes, *, position: int = 0) -> None:
        self.data = data
        self.position = position

    @property
    def remaining(self) -> int:
        return len(self.data) - self.position

    def require(self, size: int) -> None:
        if size < 0 or self.position + size > len(self.data):
            raise TruncatedDataError(position=self.position, requested=size, available=self.remaining)

    def skip(self, size: int) -> None:
        self.require(size)
        self.position += size

    def read_bytes(self, size: int) -> bytes:
        self.require(size)
        chunk = self.data[self.position : self.position + size]
        self.position += size
        return chunk

    def peek_uint8(self) -> int:
        self.require(UINT8.size)
        value: int = UINT8.unpack_from(self.data, self.position)[0]
        return value

    def peek_uint16(self) -> int:
        self.require(UINT16.size)
        value: int = UINT16.unpack_from(self.data, self.position)[0]
        return value

    def unpack(self, layout: struct.Struct) -> int:
        self.require(layout.size)
        value: int = layout.unpack_from(self.data, self.position)[0]
        self.position += layout.size
        return value

    def read_uint8(self) -> int:
        return self.unpack(UINT8)

    def read_int8(self) -> int:
        return self.unpack(INT8)

    def read_uint16(self) -> int:
        return self.unpack(UINT16)

    def read_int16(self) -> int:
        return self.unpack(INT16)

    def read_uint32(self) -> int:
        return self.unpack(UINT32)

    def read_uint64(self) -> int:
        return self.unpack(UINT64)

    def read_null_terminated(self) -> bytes:
        end = self.data.find(NULL_BYTE, self.position)
        if end < 0:
            raise TruncatedDataError(position=self.position, requested=self.remaining + 1, available=self.remaining)
        chunk = self.data[self.position : end]
        self.position = end + 1
        return chunk
