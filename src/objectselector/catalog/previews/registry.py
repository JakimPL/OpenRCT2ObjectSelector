from typing import Final

from objectselector.catalog.previews.buildings import park_entrance_views, station_views
from objectselector.catalog.previews.generic import indexed_views
from objectselector.catalog.previews.paths import legacy_footpath_views, railings_views
from objectselector.catalog.previews.paths import surface_views as footpath_surface_views
from objectselector.catalog.previews.rides import ride_views
from objectselector.catalog.previews.scenery import large_scenery_views
from objectselector.catalog.previews.source import BuiltView, PreviewBuilder, PreviewSource
from objectselector.catalog.previews.terrain import edge_views
from objectselector.catalog.previews.terrain import surface_views as terrain_surface_views
from objectselector.catalog.previews.water import water_views
from objectselector.catalog.record import ViewRole
from objectselector.objects.types import ObjectType

SCENERY_ROTATION_IMAGES: Final = (0, 1, 2, 3)
FLAT_ROTATION_IMAGES: Final = (0, 1)

PREVIEW_BUILDERS: Final[dict[ObjectType, PreviewBuilder]] = {
    ObjectType.RIDE: ride_views,
    ObjectType.SMALL_SCENERY: indexed_views(ViewRole.ROTATION, SCENERY_ROTATION_IMAGES),
    ObjectType.LARGE_SCENERY: large_scenery_views,
    ObjectType.WALL: indexed_views(ViewRole.ROTATION, FLAT_ROTATION_IMAGES),
    ObjectType.BANNER: indexed_views(ViewRole.ROTATION, FLAT_ROTATION_IMAGES),
    ObjectType.FOOTPATH: legacy_footpath_views,
    ObjectType.SCENERY_GROUP: indexed_views(ViewRole.PREVIEW, (1,)),
    ObjectType.PARK_ENTRANCE: park_entrance_views,
    ObjectType.WATER: water_views,
    ObjectType.TERRAIN_SURFACE: terrain_surface_views,
    ObjectType.TERRAIN_EDGE: edge_views,
    ObjectType.STATION: station_views,
    ObjectType.FOOTPATH_SURFACE: footpath_surface_views,
    ObjectType.FOOTPATH_RAILINGS: railings_views,
}


def first_image(source: PreviewSource) -> tuple[BuiltView, ...]:
    return indexed_views(ViewRole.PREVIEW, (0,))(source)


def build_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    """Builds the pictures that show an object; the first one is what its card displays."""
    builder = PREVIEW_BUILDERS.get(source.object_type)
    return builder(source) if builder is not None else first_image(source)
