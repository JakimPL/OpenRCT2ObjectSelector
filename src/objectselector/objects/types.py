from enum import StrEnum
from typing import Final


class ObjectType(StrEnum):
    """OpenRCT2 object types, named as in the ``objectType`` field of ``object.json``.

    Members are declared in OpenRCT2's internal order, which park files use to number the types.
    """

    RIDE = "ride"
    SMALL_SCENERY = "scenery_small"
    LARGE_SCENERY = "scenery_large"
    WALL = "scenery_wall"
    BANNER = "footpath_banner"
    FOOTPATH = "footpath_legacy"
    PATH_ADDITION = "footpath_item"
    SCENERY_GROUP = "scenery_group"
    PARK_ENTRANCE = "park_entrance"
    WATER = "water"
    SCENARIO_META = "scenario_meta"
    TERRAIN_SURFACE = "terrain_surface"
    TERRAIN_EDGE = "terrain_edge"
    STATION = "station"
    MUSIC = "music"
    FOOTPATH_SURFACE = "footpath_surface"
    FOOTPATH_RAILINGS = "footpath_railings"
    AUDIO = "audio"
    PEEP_NAMES = "peep_names"
    PEEP_ANIMATIONS = "peep_animations"
    CLIMATE = "climate"

    @property
    def park_index(self) -> int:
        return PARK_ORDER.index(self)


PARK_ORDER: Final[tuple[ObjectType, ...]] = tuple(ObjectType)
LEGACY_ORDER: Final[tuple[ObjectType, ...]] = PARK_ORDER[: PARK_ORDER.index(ObjectType.SCENARIO_META) + 1]
