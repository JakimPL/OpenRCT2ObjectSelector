from collections.abc import Callable
from typing import Final

from pydantic import JsonValue

from objectselector.catalog.details.model import ObjectDetails
from objectselector.catalog.details.paths import json_railings, json_surface, legacy_footpath
from objectselector.catalog.details.rides import json_ride, legacy_ride
from objectselector.catalog.details.scenery import json_large_scenery, legacy_large_scenery
from objectselector.catalog.details.terrain import json_terrain_edge, json_terrain_surface
from objectselector.catalog.details.water import json_water, legacy_water
from objectselector.formats.dat.reader import LegacyObject
from objectselector.objects.types import ObjectType

type LegacyReader = Callable[[LegacyObject], ObjectDetails]
type JsonReader = Callable[[dict[str, JsonValue]], ObjectDetails]

LEGACY_READERS: Final[dict[ObjectType, LegacyReader]] = {
    ObjectType.RIDE: legacy_ride,
    ObjectType.LARGE_SCENERY: legacy_large_scenery,
    ObjectType.FOOTPATH: legacy_footpath,
    ObjectType.WATER: legacy_water,
}
JSON_READERS: Final[dict[ObjectType, JsonReader]] = {
    ObjectType.RIDE: json_ride,
    ObjectType.LARGE_SCENERY: json_large_scenery,
    ObjectType.FOOTPATH_SURFACE: json_surface,
    ObjectType.FOOTPATH_RAILINGS: json_railings,
    ObjectType.TERRAIN_SURFACE: json_terrain_surface,
    ObjectType.TERRAIN_EDGE: json_terrain_edge,
    ObjectType.WATER: json_water,
}


def legacy_details(legacy: LegacyObject) -> ObjectDetails | None:
    """Facts specific to the object's type, for the types that have any."""
    reader = LEGACY_READERS.get(legacy.object_type)
    return reader(legacy) if reader is not None else None


def json_details(object_type: ObjectType, properties: dict[str, JsonValue]) -> ObjectDetails | None:
    reader = JSON_READERS.get(object_type)
    return reader(properties) if reader is not None else None
