import numpy as np

from objectselector.catalog.previews.buildings import park_entrance_views, station_views
from objectselector.catalog.previews.source import PreviewSource
from objectselector.catalog.record import ViewRole
from objectselector.graphics.slots import ImageSlot
from objectselector.objects.types import ObjectType
from tests.fixtures.slots import value_of


def test_station_with_an_odd_image_count_keeps_its_icon_apart(slots: tuple[ImageSlot, ...]) -> None:
    views = station_views(PreviewSource(object_type=ObjectType.STATION, slots=slots[:17], details=None))
    assert [built.view.role for built in views] == [ViewRole.PREVIEW, ViewRole.ICON]
    assert np.all(views[0].sprite.pixels == value_of(5))
    assert np.all(views[1].sprite.pixels == value_of(0))


def test_station_with_an_even_image_count_starts_at_the_first_image(slots: tuple[ImageSlot, ...]) -> None:
    views = station_views(PreviewSource(object_type=ObjectType.STATION, slots=slots[:16], details=None))
    assert [built.view.role for built in views] == [ViewRole.PREVIEW]
    assert np.all(views[0].sprite.pixels == value_of(4))


def test_park_entrance_joins_its_three_pieces(slots: tuple[ImageSlot, ...]) -> None:
    views = park_entrance_views(PreviewSource(object_type=ObjectType.PARK_ENTRANCE, slots=slots, details=None))
    preview = views[0].sprite
    assert (preview.x_offset, preview.y_offset) == (-32, 14)
    assert preview.pixels.shape == (62, 128)
    assert set(np.unique(preview.pixels).tolist()) == {0, value_of(0), value_of(1), value_of(2)}
