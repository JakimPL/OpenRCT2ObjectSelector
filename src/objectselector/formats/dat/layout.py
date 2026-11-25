from dataclasses import dataclass
from typing import Final

from objectselector.errors import UnsupportedObjectError
from objectselector.objects.types import ObjectType

SMALL_SCENERY_FLAGS_OFFSET: Final = 6
SMALL_SCENERY_HEIGHT_OFFSET: Final = 10
SCENERY_FLAGS_OFFSET: Final = 7
WALL_HEIGHT_OFFSET: Final = 8
PATH_ADDITION_FLAGS_OFFSET: Final = 6


@dataclass(frozen=True)
class FieldLocation:
    offset: int
    size: int


@dataclass(frozen=True)
class LegacyLayout:
    """Where the parts of a decoded DAT object of one type sit, following OpenRCT2's legacy readers."""

    header_size: int
    string_table_count: int
    has_scenery_group: bool
    flags: FieldLocation | None
    height: FieldLocation | None


RIDE_LAYOUT: Final = LegacyLayout(
    header_size=0x1C2, string_table_count=3, has_scenery_group=False, flags=None, height=None
)
SMALL_SCENERY_LAYOUT: Final = LegacyLayout(
    header_size=0x1C,
    string_table_count=1,
    has_scenery_group=True,
    flags=FieldLocation(offset=SMALL_SCENERY_FLAGS_OFFSET, size=4),
    height=FieldLocation(offset=SMALL_SCENERY_HEIGHT_OFFSET, size=1),
)
LARGE_SCENERY_LAYOUT: Final = LegacyLayout(
    header_size=0x16,
    string_table_count=1,
    has_scenery_group=True,
    flags=FieldLocation(offset=SCENERY_FLAGS_OFFSET, size=1),
    height=None,
)
WALL_LAYOUT: Final = LegacyLayout(
    header_size=0x0E,
    string_table_count=1,
    has_scenery_group=True,
    flags=FieldLocation(offset=SCENERY_FLAGS_OFFSET, size=1),
    height=FieldLocation(offset=WALL_HEIGHT_OFFSET, size=1),
)
BANNER_LAYOUT: Final = LegacyLayout(
    header_size=0x0C,
    string_table_count=1,
    has_scenery_group=True,
    flags=FieldLocation(offset=SCENERY_FLAGS_OFFSET, size=1),
    height=None,
)
FOOTPATH_LAYOUT: Final = LegacyLayout(
    header_size=0x0E, string_table_count=1, has_scenery_group=False, flags=None, height=None
)
PATH_ADDITION_LAYOUT: Final = LegacyLayout(
    header_size=0x0E,
    string_table_count=1,
    has_scenery_group=True,
    flags=FieldLocation(offset=PATH_ADDITION_FLAGS_OFFSET, size=2),
    height=None,
)
SCENERY_GROUP_LAYOUT: Final = LegacyLayout(
    header_size=0x10E, string_table_count=1, has_scenery_group=False, flags=None, height=None
)
PARK_ENTRANCE_LAYOUT: Final = LegacyLayout(
    header_size=0x08, string_table_count=1, has_scenery_group=False, flags=None, height=None
)
WATER_LAYOUT: Final = LegacyLayout(
    header_size=0x10, string_table_count=1, has_scenery_group=False, flags=None, height=None
)


LAYOUTS: Final[dict[ObjectType, LegacyLayout]] = {
    ObjectType.RIDE: RIDE_LAYOUT,
    ObjectType.SMALL_SCENERY: SMALL_SCENERY_LAYOUT,
    ObjectType.LARGE_SCENERY: LARGE_SCENERY_LAYOUT,
    ObjectType.WALL: WALL_LAYOUT,
    ObjectType.BANNER: BANNER_LAYOUT,
    ObjectType.FOOTPATH: FOOTPATH_LAYOUT,
    ObjectType.PATH_ADDITION: PATH_ADDITION_LAYOUT,
    ObjectType.SCENERY_GROUP: SCENERY_GROUP_LAYOUT,
    ObjectType.PARK_ENTRANCE: PARK_ENTRANCE_LAYOUT,
    ObjectType.WATER: WATER_LAYOUT,
}


def layout_for(object_type: ObjectType) -> LegacyLayout:
    layout = LAYOUTS.get(object_type)
    if layout is None:
        raise UnsupportedObjectError(object_type)
    return layout
