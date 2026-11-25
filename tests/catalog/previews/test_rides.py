import numpy as np

from objectselector.catalog.details.model import CarSprites, RideDetails
from objectselector.catalog.previews.rides import ride_views
from objectselector.catalog.previews.source import BuiltView, PreviewSource
from objectselector.catalog.record import ViewRole
from objectselector.graphics.slots import EmptySlot, ImageSlot
from objectselector.objects.rides import RideCategory
from objectselector.objects.types import ObjectType
from tests.fixtures.slots import value_of


def ride(*cars: CarSprites) -> RideDetails:
    return RideDetails(
        kind="ride",
        ride_types=("wooden_rc",),
        category=RideCategory.ROLLER_COASTER,
        minimum_cars=1,
        maximum_cars=1,
        seats=0,
        sells=(),
        cars=cars,
        expected_images=0,
    )


def shown(views: tuple[BuiltView, ...]) -> list[tuple[ViewRole, int, int]]:
    return [(built.view.role, built.view.number, int(np.max(built.sprite.pixels))) for built in views]


def test_ride_shows_its_previews_then_each_car_from_four_sides(slots: tuple[ImageSlot, ...]) -> None:
    table = (slots[0], EmptySlot(), EmptySlot(), *slots[3:])
    details = ride(
        CarSprites(first_image=3, rotation_frames=32, frames_per_rotation=2),
        CarSprites(first_image=100, rotation_frames=4, frames_per_rotation=1),
    )
    views = ride_views(PreviewSource(object_type=ObjectType.RIDE, slots=table, details=details))
    assert shown(views) == [
        (ViewRole.PREVIEW, 1, value_of(0)),
        *[(ViewRole.CAR, 1, value_of(3 + rotation * 2)) for rotation in (4, 12, 20, 28)],
        *[(ViewRole.CAR, 2, value_of(100 + rotation)) for rotation in (0, 1, 2, 3)],
    ]


def test_stall_with_a_short_image_table_shows_the_pictures_it_has(slots: tuple[ImageSlot, ...]) -> None:
    details = ride(CarSprites(first_image=3, rotation_frames=32, frames_per_rotation=1))
    views = ride_views(PreviewSource(object_type=ObjectType.RIDE, slots=slots[:6], details=details))
    assert [view for view in shown(views) if view[0] == ViewRole.CAR] == [
        (ViewRole.CAR, 1, value_of(3)),
        (ViewRole.CAR, 1, value_of(4)),
        (ViewRole.CAR, 1, value_of(5)),
    ]


def test_ride_without_details_shows_only_previews(slots: tuple[ImageSlot, ...]) -> None:
    views = ride_views(PreviewSource(object_type=ObjectType.RIDE, slots=slots, details=None))
    assert [built.view.role for built in views] == [ViewRole.PREVIEW] * 3
