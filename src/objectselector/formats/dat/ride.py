from dataclasses import dataclass
from typing import Final

from objectselector.objects.cars import (
    COMBINED_SPINNING_FRAMES,
    SPINNING_FRAMES,
    CarFlag,
    CarSpec,
    LegacySpriteFlag,
    legacy_group_frames,
)

RIDE_TYPES_OFFSET: Final = 0x0C
RIDE_TYPE_COUNT: Final = 3
MINIMUM_CARS_OFFSET: Final = 0x0F
MAXIMUM_CARS_OFFSET: Final = 0x10
DEFAULT_CAR_OFFSET: Final = 0x14
CARS_OFFSET: Final = 0x1A
CAR_SIZE: Final = 0x65
CAR_COUNT: Final = 4
SHOP_ITEMS_OFFSET: Final = 0x1C0
SHOP_ITEM_COUNT: Final = 2
NO_VALUE: Final = 0xFF
CAR_SEATS_OFFSET: Final = 11
CAR_SPRITE_FLAGS_OFFSET: Final = 12
CAR_ANIMATION_OFFSET: Final = 17
CAR_FLAGS_OFFSET: Final = 18
CAR_SEATING_ROWS_OFFSET: Final = 84
CAR_VERTICAL_FRAMES_OFFSET: Final = 96
SEAT_COUNT_MASK: Final = 0x7F
OBSERVATION_TOWER_ANIMATION: Final = 6


@dataclass(frozen=True)
class LegacyRide:
    """The ride facts kept in the fixed header of a DAT ride object."""

    ride_types: tuple[int, ...]
    minimum_cars: int
    maximum_cars: int
    default_car: int
    shop_items: tuple[int, ...]
    cars: tuple[CarSpec, ...]


def number(data: bytes, offset: int, size: int) -> int:
    return int.from_bytes(data[offset : offset + size], "little")


def spinning_frames(flags: CarFlag) -> int:
    if CarFlag.SPINNING_WITH_FIXED_BASE in flags:
        return COMBINED_SPINNING_FRAMES
    return SPINNING_FRAMES if CarFlag.SPINNING in flags else 0


def read_car(car: bytes) -> CarSpec:
    flags = CarFlag(number(car, CAR_FLAGS_OFFSET, 4) & sum(CarFlag))
    sprite_flags = LegacySpriteFlag(number(car, CAR_SPRITE_FLAGS_OFFSET, 2))
    return CarSpec(
        flags=flags,
        group_frames=legacy_group_frames(sprite_flags, flags),
        seats=car[CAR_SEATS_OFFSET] & SEAT_COUNT_MASK,
        seating_rows=car[CAR_SEATING_ROWS_OFFSET],
        vertical_frames_override=car[CAR_VERTICAL_FRAMES_OFFSET],
        spinning_frames=spinning_frames(flags),
        is_observation_tower=car[CAR_ANIMATION_OFFSET] == OBSERVATION_TOWER_ANIMATION,
    )


def present(values: bytes) -> tuple[int, ...]:
    return tuple(value for value in values if value != NO_VALUE)


def read_legacy_ride(header: bytes) -> LegacyRide:
    """Reads ride types, train sizes, shop items and the four car entries from a ride's 0x1C2-byte header."""
    return LegacyRide(
        ride_types=present(header[RIDE_TYPES_OFFSET : RIDE_TYPES_OFFSET + RIDE_TYPE_COUNT]),
        minimum_cars=header[MINIMUM_CARS_OFFSET],
        maximum_cars=header[MAXIMUM_CARS_OFFSET],
        default_car=header[DEFAULT_CAR_OFFSET],
        shop_items=present(header[SHOP_ITEMS_OFFSET : SHOP_ITEMS_OFFSET + SHOP_ITEM_COUNT]),
        cars=tuple(
            read_car(header[CARS_OFFSET + index * CAR_SIZE : CARS_OFFSET + (index + 1) * CAR_SIZE])
            for index in range(CAR_COUNT)
        ),
    )
