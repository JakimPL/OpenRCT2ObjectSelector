from typing import Final

from objectselector.objects.types import ObjectType

STANDARD_LIMIT: Final = 255
LARGE_LIMIT: Final = 2047
SINGLE: Final = 1

OBJECT_LIMITS: Final[dict[ObjectType, int]] = {
    ObjectType.RIDE: LARGE_LIMIT,
    ObjectType.SMALL_SCENERY: LARGE_LIMIT,
    ObjectType.LARGE_SCENERY: LARGE_LIMIT,
    ObjectType.WALL: LARGE_LIMIT,
    ObjectType.BANNER: STANDARD_LIMIT,
    ObjectType.FOOTPATH: STANDARD_LIMIT,
    ObjectType.PATH_ADDITION: STANDARD_LIMIT,
    ObjectType.SCENERY_GROUP: STANDARD_LIMIT,
    ObjectType.PARK_ENTRANCE: STANDARD_LIMIT,
    ObjectType.WATER: SINGLE,
    ObjectType.SCENARIO_META: SINGLE,
    ObjectType.TERRAIN_SURFACE: STANDARD_LIMIT,
    ObjectType.TERRAIN_EDGE: STANDARD_LIMIT,
    ObjectType.STATION: STANDARD_LIMIT,
    ObjectType.MUSIC: STANDARD_LIMIT,
    ObjectType.FOOTPATH_SURFACE: STANDARD_LIMIT,
    ObjectType.FOOTPATH_RAILINGS: STANDARD_LIMIT,
    ObjectType.AUDIO: STANDARD_LIMIT,
    ObjectType.PEEP_NAMES: SINGLE,
    ObjectType.PEEP_ANIMATIONS: STANDARD_LIMIT,
    ObjectType.CLIMATE: SINGLE,
}

PARK_FILE_TYPES: Final[frozenset[ObjectType]] = frozenset(ObjectType) - {ObjectType.SCENARIO_META, ObjectType.AUDIO}
