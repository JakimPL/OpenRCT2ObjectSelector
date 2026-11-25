import numpy as np

from objectselector.catalog.details.model import TerrainEdgeDetails, TerrainSurfaceDetails
from objectselector.catalog.previews.source import PreviewSource
from objectselector.catalog.previews.terrain import edge_views, surface_views
from objectselector.catalog.record import ViewRole
from objectselector.graphics.slots import ImageSlot
from objectselector.objects.types import ObjectType
from tests.fixtures.slots import value_of


def test_surface_preview_is_a_window_filled_with_the_flat_tile(slots: tuple[ImageSlot, ...]) -> None:
    details = TerrainSurfaceDetails(kind="terrain_surface", smooths=True, preview_entry=2)
    views = surface_views(PreviewSource(object_type=ObjectType.TERRAIN_SURFACE, slots=slots, details=details))
    assert [built.view.role for built in views] == [ViewRole.PREVIEW, ViewRole.ICON]
    assert views[0].sprite.pixels.shape == (112, 112)
    assert np.all(views[0].sprite.pixels == value_of(1 + 6 + 2 * 19))


def test_surface_without_smoothing_starts_its_image_sets_after_the_icon(slots: tuple[ImageSlot, ...]) -> None:
    details = TerrainSurfaceDetails(kind="terrain_surface", smooths=False, preview_entry=0)
    views = surface_views(PreviewSource(object_type=ObjectType.TERRAIN_SURFACE, slots=slots, details=details))
    assert np.all(views[0].sprite.pixels == value_of(1))


def test_edge_preview_stacks_the_same_face_twice(slots: tuple[ImageSlot, ...]) -> None:
    details = TerrainEdgeDetails(kind="terrain_edge", has_doors=False)
    views = edge_views(PreviewSource(object_type=ObjectType.TERRAIN_EDGE, slots=slots, details=details))
    assert views[0].sprite.pixels.shape == (48, 64)
    assert np.all(views[0].sprite.pixels == value_of(6))
