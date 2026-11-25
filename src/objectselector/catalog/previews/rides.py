from typing import Final

from objectselector.catalog.details.model import CarSprites, RideDetails
from objectselector.catalog.previews.source import BuiltView, PreviewSource
from objectselector.catalog.record import ObjectView, ViewRole

PREVIEW_IMAGES: Final = (0, 1, 2)
ANGLES_PER_CAR: Final = 4
MAXIMUM_CARS_SHOWN: Final = 4


def angle_rotations(car: CarSprites) -> list[int]:
    """Picks up to four evenly spread rotation frames, starting an eighth turn in where the car has enough frames.

    The eighth-turn start shows cars from their corners, which reveals both a side and an end.
    """
    count = min(ANGLES_PER_CAR, car.rotation_frames)
    step = car.rotation_frames // count
    start = step // 2
    return [start + index * step for index in range(count)]


def car_image_indices(car: CarSprites, image_count: int) -> list[int]:
    """Finds the images to show for a car.

    Stalls and many flat rides declare a full turn of car images yet store only a few pictures of the building.
    Their image table ends before the declared turn does, so the pictures that are there are shown in order.
    """
    available = image_count - car.first_image
    if available >= car.rotation_frames * car.frames_per_rotation:
        return [car.first_image + rotation * car.frames_per_rotation for rotation in angle_rotations(car)]
    return list(range(car.first_image, car.first_image + max(0, min(ANGLES_PER_CAR, available))))


def car_views(source: PreviewSource, car: CarSprites, number: int) -> list[BuiltView]:
    images = car_image_indices(car, len(source.slots))
    return [
        BuiltView(view=ObjectView(role=ViewRole.CAR, number=number), sprite=source.sprite(image)) for image in images
    ]


def ride_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    """Shows the game's preview pictures first, then each car from four sides."""
    previews = [
        BuiltView(view=ObjectView(role=ViewRole.PREVIEW, number=number), sprite=source.sprite(index))
        for number, index in enumerate(PREVIEW_IMAGES, start=1)
    ]
    details = source.details
    cars = details.cars[:MAXIMUM_CARS_SHOWN] if isinstance(details, RideDetails) else ()
    views = previews + [view for number, car in enumerate(cars, start=1) for view in car_views(source, car, number)]
    return tuple(view for view in views if not view.sprite.is_empty)
