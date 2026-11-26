from dataclasses import dataclass
from typing import Final

import numpy as np
import numpy.typing as npt

from objectselector import messages
from objectselector.errors import ParkFormatError
from objectselector.formats.park.stream import INTEGER_SIZE
from objectselector.objects.types import ObjectType

ELEMENT_SIZE: Final = 16
HEADER_SIZE: Final = 3 * INTEGER_SIZE
COUNT_OFFSET: Final = 2 * INTEGER_SIZE
NO_INDEX: Final = 0xFFFF
TYPE_MASK: Final = 0x3C
TYPE_SHIFT: Final = 2
SURFACE: Final = 0
PATH: Final = 1
SMALL_SCENERY: Final = 3
ENTRANCE: Final = 4
WALL: Final = 5
LARGE_SCENERY: Final = 6
BANNER: Final = 7
PARK_ENTRANCE_KIND: Final = 2
PATH_LEGACY_FLAG: Final = 0x20
ENTRANCE_LEGACY_PATH_FLAG: Final = 0x01

type Elements = npt.NDArray[np.uint8]
type Mask = npt.NDArray[np.bool_]


@dataclass(frozen=True)
class TileUsage:
    """The object slots and banner numbers the map's tile elements refer to."""

    slots: dict[ObjectType, frozenset[int]]
    banners: frozenset[int]


def read_elements(data: bytes) -> Elements:
    """Reads the map as rows of 16 bytes, one row per tile element, exactly as OpenRCT2 stores them."""
    if len(data) < HEADER_SIZE:
        raise ParkFormatError(messages.PARK_TILES_DAMAGED)
    count = int.from_bytes(data[COUNT_OFFSET:HEADER_SIZE], "little")
    if HEADER_SIZE + count * ELEMENT_SIZE > len(data):
        raise ParkFormatError(messages.PARK_TILES_DAMAGED)
    flat = np.frombuffer(data, dtype=np.uint8, count=count * ELEMENT_SIZE, offset=HEADER_SIZE)
    return flat.reshape(count, ELEMENT_SIZE)


def words(elements: Elements, offset: int) -> npt.NDArray[np.uint16]:
    """The 16-bit number stored at a byte offset of each element."""
    low = elements[:, offset].astype(np.uint16)
    high = elements[:, offset + 1].astype(np.uint16)
    return low | (high << np.uint16(8))


def distinct(values: npt.NDArray[np.uint16] | npt.NDArray[np.uint8], chosen: Mask) -> frozenset[int]:
    found: list[int] = np.unique(values[chosen]).tolist()
    return frozenset(value for value in found if value != NO_INDEX)


def read_tile_usage(data: bytes) -> TileUsage:
    """Collects every object slot the map uses, following what OpenRCT2's editor counts as "in use".

    Paths name either a legacy footpath or a surface and railings pair, path additions are stored one higher than
    their slot, and only park entrances (among entrance elements) name an entrance object and the path under it.
    """
    elements = read_elements(data)
    kinds = (elements[:, 0] & TYPE_MASK) >> TYPE_SHIFT
    first = words(elements, 5)
    is_path = kinds == PATH
    legacy_path = is_path & ((elements[:, 11] & PATH_LEGACY_FLAG) != 0)
    with_addition = is_path & (elements[:, 9] != 0)
    park_entrance = (kinds == ENTRANCE) & (elements[:, 5] == PARK_ENTRANCE_KIND)
    entrance_legacy_path = park_entrance & ((elements[:, 12] & ENTRANCE_LEGACY_PATH_FLAG) != 0)
    entrance_path = words(elements, 8)
    additions = elements[:, 9].astype(np.uint16) - np.uint16(1)
    slots = {
        ObjectType.TERRAIN_SURFACE: distinct(elements[:, 9], kinds == SURFACE),
        ObjectType.TERRAIN_EDGE: distinct(elements[:, 10], kinds == SURFACE),
        ObjectType.FOOTPATH: distinct(first, legacy_path) | distinct(entrance_path, entrance_legacy_path),
        ObjectType.FOOTPATH_SURFACE: distinct(first, is_path & ~legacy_path)
        | distinct(entrance_path, park_entrance & ~entrance_legacy_path),
        ObjectType.FOOTPATH_RAILINGS: distinct(words(elements, 7), is_path & ~legacy_path),
        ObjectType.PATH_ADDITION: distinct(additions, with_addition),
        ObjectType.SMALL_SCENERY: distinct(first, kinds == SMALL_SCENERY),
        ObjectType.WALL: distinct(first, kinds == WALL),
        ObjectType.LARGE_SCENERY: distinct(first, kinds == LARGE_SCENERY),
        ObjectType.PARK_ENTRANCE: distinct(words(elements, 13), park_entrance),
    }
    return TileUsage(slots=slots, banners=distinct(first, kinds == BANNER))
