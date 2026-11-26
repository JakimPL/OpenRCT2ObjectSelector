from typing import Final

from objectselector.formats.binary import ByteReader
from objectselector.formats.park.stream import skip_integers, skip_string

FIELDS_AFTER_TEXT: Final = 5


def read_banner_objects(data: bytes) -> dict[int, int]:
    """Maps each banner's number to the slot of its banner object.

    A banner is stored as its number, object slot, flags, text, then five more numbers (two colors, a ride and a
    position).
    """
    reader = ByteReader(data)
    objects: dict[int, int] = {}
    for _ in range(reader.read_uint32()):
        number = reader.read_uint32()
        objects[number] = reader.read_uint32()
        skip_integers(reader, 1)
        skip_string(reader)
        skip_integers(reader, FIELDS_AFTER_TEXT)
    return objects
