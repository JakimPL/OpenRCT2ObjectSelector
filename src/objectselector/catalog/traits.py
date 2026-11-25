from typing import Final

from pydantic import JsonValue

from objectselector.catalog.record import NO_TRAITS, ObjectTraits
from objectselector.formats.dat.reader import LegacyObject
from objectselector.objects.types import ObjectType

SMALL_ROTATABLE: Final = 1 << 3
SMALL_PRIMARY: Final = 1 << 10
SMALL_SECONDARY: Final = 1 << 19
SMALL_TERTIARY: Final = 1 << 29
LARGE_PRIMARY: Final = 1 << 0
LARGE_SECONDARY: Final = 1 << 1
LARGE_TERTIARY: Final = 1 << 6
WALL_PRIMARY: Final = 1 << 0
WALL_SECONDARY: Final = 1 << 6
WALL_TERTIARY: Final = 1 << 7
BANNER_PRIMARY: Final = 1 << 0


def legacy_traits(legacy: LegacyObject) -> ObjectTraits:
    flags = legacy.header.flags
    match legacy.object_type:
        case ObjectType.SMALL_SCENERY:
            return ObjectTraits(
                has_primary_colour=bool(flags & SMALL_PRIMARY),
                has_secondary_colour=bool(flags & SMALL_SECONDARY),
                has_tertiary_colour=bool(flags & SMALL_TERTIARY),
                is_rotatable=bool(flags & SMALL_ROTATABLE),
                height=legacy.header.height,
                tile_count=1,
            )
        case ObjectType.LARGE_SCENERY:
            return ObjectTraits(
                has_primary_colour=bool(flags & LARGE_PRIMARY),
                has_secondary_colour=bool(flags & LARGE_SECONDARY),
                has_tertiary_colour=bool(flags & LARGE_TERTIARY),
                is_rotatable=True,
                height=max((tile.z + tile.clearance for tile in legacy.tiles), default=None),
                tile_count=len(legacy.tiles),
            )
        case ObjectType.WALL:
            return ObjectTraits(
                has_primary_colour=bool(flags & WALL_PRIMARY),
                has_secondary_colour=bool(flags & WALL_SECONDARY),
                has_tertiary_colour=bool(flags & WALL_TERTIARY),
                is_rotatable=True,
                height=legacy.header.height,
                tile_count=1,
            )
        case ObjectType.BANNER:
            return NO_TRAITS.model_copy(update={"has_primary_colour": bool(flags & BANNER_PRIMARY)})
        case _:
            return NO_TRAITS


def json_flag(properties: dict[str, JsonValue], key: str) -> bool:
    return properties.get(key) is True


def json_height(properties: dict[str, JsonValue]) -> int | None:
    height = properties.get("height")
    return height if isinstance(height, int) else None


def json_tile_count(object_type: ObjectType, properties: dict[str, JsonValue]) -> int | None:
    tiles = properties.get("tiles")
    if isinstance(tiles, list):
        return len(tiles)
    return 1 if object_type in (ObjectType.SMALL_SCENERY, ObjectType.WALL) else None


def json_traits(object_type: ObjectType, properties: dict[str, JsonValue]) -> ObjectTraits:
    return ObjectTraits(
        has_primary_colour=json_flag(properties, "hasPrimaryColour"),
        has_secondary_colour=json_flag(properties, "hasSecondaryColour"),
        has_tertiary_colour=json_flag(properties, "hasTertiaryColour"),
        is_rotatable=json_flag(properties, "isRotatable") or object_type in (ObjectType.LARGE_SCENERY, ObjectType.WALL),
        height=json_height(properties),
        tile_count=json_tile_count(object_type, properties),
    )
