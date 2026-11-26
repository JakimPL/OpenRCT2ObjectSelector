import struct
from dataclasses import dataclass
from typing import Final

from objectselector.formats.binary import ByteReader

INTEGER: Final = struct.Struct("<I")
INTEGER_SIZE: Final = INTEGER.size
WIDE_INTEGER_SIZE: Final = 8
ARRAY_HEADER_SIZE: Final = 2 * INTEGER_SIZE


@dataclass(frozen=True)
class ArrayHeader:
    """The two numbers in front of every array in a park chunk.

    ``element_size`` is the size shared by all elements, or 0 when they differ in size (or the array is empty).
    """

    count: int
    element_size: int


def read_array_header(reader: ByteReader) -> ArrayHeader:
    return ArrayHeader(count=reader.read_uint32(), element_size=reader.read_uint32())


def skip_array(reader: ByteReader) -> None:
    """Passes over an array whose elements all have the same size, which its header then states."""
    header = read_array_header(reader)
    reader.skip(header.count * header.element_size)


def skip_integers(reader: ByteReader, count: int) -> None:
    """Passes over whole numbers of up to 32 bits; the park stream stores each of them in four bytes."""
    reader.skip(count * INTEGER_SIZE)


def skip_string(reader: ByteReader) -> None:
    reader.read_null_terminated()


def pack_integers(*values: int) -> bytes:
    return b"".join(INTEGER.pack(value) for value in values)


def pack_array_header(count: int, element_size: int) -> bytes:
    """Writes an array header the way OpenRCT2 does: empty arrays state no element size."""
    return pack_integers(count, element_size if count else 0)
