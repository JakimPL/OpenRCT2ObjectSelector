from objectselector.catalog.record import ObjectView, ViewRole
from objectselector.catalog.views import comparison_sprites
from objectselector.graphics.slots import ImageSlot


def test_rides_are_compared_by_their_cars(slots: tuple[ImageSlot, ...]) -> None:
    views = (
        ObjectView(role=ViewRole.PREVIEW, number=1),
        ObjectView(role=ViewRole.CAR, number=1),
        ObjectView(role=ViewRole.CAR, number=1),
    )
    sprites = tuple(slot.load() for slot in slots[:3])
    assert comparison_sprites(views, sprites) == sprites[1:]


def test_objects_without_cars_are_compared_by_every_picture(slots: tuple[ImageSlot, ...]) -> None:
    views = (ObjectView(role=ViewRole.PREVIEW, number=1), ObjectView(role=ViewRole.ICON, number=1))
    sprites = tuple(slot.load() for slot in slots[:2])
    assert comparison_sprites(views, sprites) == sprites
