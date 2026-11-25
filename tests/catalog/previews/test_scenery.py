import numpy as np

from objectselector.catalog.details.model import LargeSceneryDetails, TileOffset
from objectselector.catalog.details.scenery import json_large_scenery
from objectselector.catalog.previews.scenery import large_scenery_views
from objectselector.catalog.previews.source import PreviewSource
from objectselector.catalog.record import ViewRole
from objectselector.graphics.slots import EmptySlot, ImageSlot
from objectselector.objects.types import ObjectType
from tests.fixtures.slots import value_of

TWO_TILES = LargeSceneryDetails(kind="large_scenery", tiles=(TileOffset(x=0, y=0, z=0), TileOffset(x=32, y=0, z=16)))


def test_tiles_are_drawn_where_the_game_puts_them_in_each_rotation(slots: tuple[ImageSlot, ...]) -> None:
    views = large_scenery_views(PreviewSource(object_type=ObjectType.LARGE_SCENERY, slots=slots, details=TWO_TILES))
    assert [(built.view.role, built.view.number) for built in views] == [(ViewRole.ROTATION, n) for n in (1, 2, 3, 4)]
    first = views[0].sprite
    assert (first.x_offset, first.y_offset) == (-32, 0)
    assert first.pixels.shape == (32, 96)
    assert first.pixels[0, 0] == value_of(8)
    assert first.pixels[0, 95] == value_of(4)
    second = views[1].sprite
    assert (second.x_offset, second.y_offset) == (-32, -32)
    assert set(np.unique(second.pixels).tolist()) == {0, value_of(5), value_of(9)}


def test_nearer_tiles_cover_farther_ones(slots: tuple[ImageSlot, ...]) -> None:
    stacked = LargeSceneryDetails(kind="large_scenery", tiles=(TileOffset(x=32, y=32, z=0), TileOffset(x=0, y=0, z=0)))
    views = large_scenery_views(PreviewSource(object_type=ObjectType.LARGE_SCENERY, slots=slots, details=stacked))
    sprite = views[0].sprite
    assert sprite.pixels.shape == (64, 64)
    assert np.all(sprite.pixels[:32] == value_of(8))
    assert np.all(sprite.pixels[32:] == value_of(4))


def test_objects_without_tile_pictures_show_the_scenery_window_pictures(slots: tuple[ImageSlot, ...]) -> None:
    table = (*slots[:4], *([EmptySlot()] * 8))
    views = large_scenery_views(PreviewSource(object_type=ObjectType.LARGE_SCENERY, slots=table, details=TWO_TILES))
    assert [int(built.sprite.pixels[0, 0]) for built in views] == [value_of(index) for index in range(4)]
    unknown = large_scenery_views(PreviewSource(object_type=ObjectType.LARGE_SCENERY, slots=slots, details=None))
    assert [int(built.sprite.pixels[0, 0]) for built in unknown] == [value_of(index) for index in range(4)]


def test_json_tiles_are_read_with_missing_coordinates_as_zero() -> None:
    details = json_large_scenery({"tiles": [{"x": 32, "y": 0, "clearance": 48}, {"x": 0, "y": 32, "z": 8}, "bad"]})
    assert details.tiles == (TileOffset(x=32, y=0, z=0), TileOffset(x=0, y=32, z=8))
