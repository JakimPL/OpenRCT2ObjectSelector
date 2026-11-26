from typing import Final

from objectselector.formats.binary import ByteReader
from objectselector.formats.park.stream import INTEGER_SIZE, pack_array_header, pack_integers, read_array_header
from objectselector.objects.types import PARK_ORDER, ObjectType

ENTRY_SIZE: Final = 2 * INTEGER_SIZE
PASSIVE_TYPES: Final = frozenset(
    {
        ObjectType.SMALL_SCENERY,
        ObjectType.LARGE_SCENERY,
        ObjectType.WALL,
        ObjectType.BANNER,
        ObjectType.PATH_ADDITION,
    }
)

type RestrictedSlot = tuple[ObjectType, int]


def read_restricted(data: bytes) -> tuple[RestrictedSlot, ...]:
    """Reads the scenery the park shows on its map but keeps out of the player's building menus."""
    reader = ByteReader(data)
    entries: list[RestrictedSlot] = []
    for _ in range(read_array_header(reader).count):
        type_number = reader.read_uint32()
        slot = reader.read_uint32()
        if type_number < len(PARK_ORDER):
            entries.append((PARK_ORDER[type_number], slot))
    return tuple(entries)


def write_restricted(entries: tuple[RestrictedSlot, ...]) -> bytes:
    body = b"".join(pack_integers(object_type.park_index, slot) for object_type, slot in entries)
    return pack_array_header(len(entries), ENTRY_SIZE) + body
