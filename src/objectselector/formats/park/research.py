from dataclasses import dataclass
from enum import IntEnum
from typing import Final

from objectselector.formats.binary import ByteReader
from objectselector.formats.park.stream import INTEGER_SIZE, pack_array_header, pack_integers, read_array_header

STATUS_FIELD_COUNT: Final = 6
ITEM_FIELD_COUNT: Final = 5
ITEM_SIZE: Final = ITEM_FIELD_COUNT * INTEGER_SIZE
PRESENT: Final = b"\x01"
ABSENT: Final = b"\x00"


class ResearchKind(IntEnum):
    SCENERY_GROUP = 0
    RIDE = 1


class ResearchCategory(IntEnum):
    """The research categories of OpenRCT2, in its numbering."""

    TRANSPORT = 0
    GENTLE = 1
    ROLLER_COASTER = 2
    THRILL = 3
    WATER = 4
    SHOP = 5
    SCENERY_GROUP = 6


@dataclass(frozen=True)
class ResearchItem:
    """Something the park can invent: a ride object or a scenery group, named by its object slot.

    ``base_ride_type`` is the game's ride-type number for rides; scenery groups leave it at zero.
    """

    kind: int
    base_ride_type: int
    slot: int
    flags: int
    category: int


@dataclass(frozen=True)
class Research:
    """The research chunk: progress numbers kept as they are, the last and next item, and both invention lists."""

    status: tuple[int, ...]
    last_item: ResearchItem | None
    next_item: ResearchItem | None
    uninvented: tuple[ResearchItem, ...]
    invented: tuple[ResearchItem, ...]


def read_item(reader: ByteReader) -> ResearchItem:
    kind, base_ride_type, slot, flags, category = (reader.read_uint32() for _ in range(ITEM_FIELD_COUNT))
    return ResearchItem(kind=kind, base_ride_type=base_ride_type, slot=slot, flags=flags, category=category)


def read_optional_item(reader: ByteReader) -> ResearchItem | None:
    return read_item(reader) if reader.read_uint8() else None


def read_items(reader: ByteReader) -> tuple[ResearchItem, ...]:
    return tuple(read_item(reader) for _ in range(read_array_header(reader).count))


def read_research(data: bytes) -> Research:
    reader = ByteReader(data)
    return Research(
        status=tuple(reader.read_uint32() for _ in range(STATUS_FIELD_COUNT)),
        last_item=read_optional_item(reader),
        next_item=read_optional_item(reader),
        uninvented=read_items(reader),
        invented=read_items(reader),
    )


def pack_item(item: ResearchItem) -> bytes:
    return pack_integers(item.kind, item.base_ride_type, item.slot, item.flags, item.category)


def pack_optional_item(item: ResearchItem | None) -> bytes:
    return PRESENT + pack_item(item) if item is not None else ABSENT


def pack_items(items: tuple[ResearchItem, ...]) -> bytes:
    return pack_array_header(len(items), ITEM_SIZE) + b"".join(pack_item(item) for item in items)


def write_research(research: Research) -> bytes:
    return (
        pack_integers(*research.status)
        + pack_optional_item(research.last_item)
        + pack_optional_item(research.next_item)
        + pack_items(research.uninvented)
        + pack_items(research.invented)
    )
