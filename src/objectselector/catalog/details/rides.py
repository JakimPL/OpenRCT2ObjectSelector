from dataclasses import dataclass
from typing import Final

from pydantic import JsonValue

from objectselector.catalog.details.model import CarSprites, RideDetails
from objectselector.formats.dat.reader import LegacyObject
from objectselector.formats.dat.ride import read_legacy_ride
from objectselector.objects.cars import (
    COMBINED_SPINNING_FRAMES,
    FEW_ROTATION_FRAMES,
    FLAT_GROUP,
    SPINNING_FRAMES,
    SPRITE_GROUPS,
    CarFlag,
    CarSpec,
    LegacySpriteFlag,
    car_images,
    legacy_group_frames,
)
from objectselector.objects.rides import (
    SHOP_ITEMS,
    RideCategory,
    RideType,
    ride_type_by_identifier,
    ride_type_by_number,
)

PREVIEW_IMAGE_COUNT: Final = 3
MAXIMUM_CARS: Final = 4
OBSERVATION_TOWER: Final = "observationTower"
OBSERVATION_TOWER_NUMBER: Final = 6
JSON_CAR_FLAGS: Final[dict[str, CarFlag]] = {
    "hasDodgemInUseLights": CarFlag.DODGEM_LIGHTS,
    "VEHICLE_ENTRY_FLAG_11": CarFlag.SIXTEEN_ROTATION_FRAMES,
    "overrideNumberOfVerticalFrames": CarFlag.OVERRIDE_VERTICAL_FRAMES,
    "hasAdditionalSpinningFrames": CarFlag.SPINNING_WITH_FIXED_BASE,
    "hasSwinging": CarFlag.SWINGING,
    "hasSpinning": CarFlag.SPINNING,
    "useSuspendedSwing": CarFlag.SUSPENDED_SWING,
    "hasVehicleAnimation": CarFlag.VEHICLE_ANIMATION,
    "useWoodenWildMouseSwing": CarFlag.WOODEN_WILD_MOUSE_SWING,
    "useSlideSwing": CarFlag.SLIDE_SWING,
}
JSON_SPRITE_FLAGS: Final[dict[str, LegacySpriteFlag]] = {
    "flat": LegacySpriteFlag.FLAT,
    "gentleSlopes": LegacySpriteFlag.GENTLE_SLOPES,
    "steepSlopes": LegacySpriteFlag.STEEP_SLOPES,
    "verticalSlopes": LegacySpriteFlag.VERTICAL_SLOPES,
    "diagonalSlopes": LegacySpriteFlag.DIAGONAL_SLOPES,
    "flatBanked": LegacySpriteFlag.FLAT_BANKED,
    "inlineTwists": LegacySpriteFlag.INLINE_TWISTS,
    "flatToGentleSlopeBankedTransitions": LegacySpriteFlag.FLAT_TO_GENTLE_BANKED,
    "diagonalGentleSlopeBankedTransitions": LegacySpriteFlag.DIAGONAL_GENTLE_BANKED,
    "gentleSlopeBankedTransitions": LegacySpriteFlag.GENTLE_BANKED_TRANSITIONS,
    "gentleSlopeBankedTurns": LegacySpriteFlag.GENTLE_BANKED_TURNS,
    "flatToGentleSlopeWhileBankedTransitions": LegacySpriteFlag.FLAT_TO_GENTLE_WHILE_BANKED,
    "corkscrews": LegacySpriteFlag.CORKSCREWS,
    "restraintAnimation": LegacySpriteFlag.RESTRAINT_ANIMATION,
    "curvedLiftHill": LegacySpriteFlag.CURVED_LIFT_HILL,
    "VEHICLE_SPRITE_FLAG_15": LegacySpriteFlag.FOUR_ROTATION_FRAMES,
}
SHOP_CAR: Final = CarSpec(
    flags=CarFlag.SPINNING,
    group_frames={FLAT_GROUP: FEW_ROTATION_FRAMES},
    seats=0,
    seating_rows=0,
    vertical_frames_override=0,
    spinning_frames=SPINNING_FRAMES,
    is_observation_tower=False,
)


@dataclass(frozen=True)
class TrainFacts:
    """What a ride object says about its trains and wares, in the same terms for DAT and JSON objects."""

    minimum_cars: int
    maximum_cars: int
    default_car: int
    sells: tuple[str, ...]


def ride_details(ride_types: list[RideType], cars: tuple[CarSpec, ...], train: TrainFacts) -> RideDetails:
    layouts = car_images(cars[:MAXIMUM_CARS], PREVIEW_IMAGE_COUNT)
    present = [layout for layout in layouts if layout is not None]
    return RideDetails(
        kind="ride",
        ride_types=tuple(ride_type.identifier for ride_type in ride_types),
        category=ride_types[0].category if ride_types else None,
        minimum_cars=train.minimum_cars,
        maximum_cars=train.maximum_cars,
        seats=cars[train.default_car].seats if train.default_car < len(cars) else 0,
        sells=train.sells,
        cars=tuple(
            CarSprites(
                first_image=layout.first_image,
                rotation_frames=layout.rotation_frames,
                frames_per_rotation=layout.frames_per_rotation,
            )
            for layout in present
        ),
        expected_images=PREVIEW_IMAGE_COUNT + sum(layout.image_count for layout in present),
    )


def legacy_ride(legacy: LegacyObject) -> RideDetails:
    ride = read_legacy_ride(legacy.header.raw)
    types = [ride_type_by_number(number) for number in ride.ride_types]
    return ride_details(
        [ride_type for ride_type in types if ride_type is not None],
        ride.cars,
        TrainFacts(
            minimum_cars=ride.minimum_cars,
            maximum_cars=ride.maximum_cars,
            default_car=ride.default_car,
            sells=tuple(SHOP_ITEMS[item] for item in ride.shop_items if item in SHOP_ITEMS),
        ),
    )


def as_list(value: JsonValue) -> list[JsonValue]:
    """Reads a property that OpenRCT2 accepts as one value or as a list of values."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def whole_number(properties: dict[str, JsonValue], key: str, default: int) -> int:
    value = properties.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else default


def json_flags[FlagT: (CarFlag, LegacySpriteFlag)](
    properties: dict[str, JsonValue], names: dict[str, FlagT], empty: FlagT
) -> FlagT:
    flags = empty
    for name, flag in names.items():
        if properties.get(name) is True:
            flags |= flag
    return flags


def json_group_frames(car: dict[str, JsonValue], flags: CarFlag) -> dict[str, int]:
    """Reads the sprite groups of a car, given the old way as sprite sets or the new way as frames per group."""
    frames = car.get("frames")
    if isinstance(frames, dict):
        return legacy_group_frames(json_flags(frames, JSON_SPRITE_FLAGS, LegacySpriteFlag(0)), flags)
    groups = car.get("spriteGroups")
    if not isinstance(groups, dict):
        return {}
    counts = {group: whole_number(groups, group, 0) for group in SPRITE_GROUPS}
    return {group: count for group, count in counts.items() if count > 0 and count & (count - 1) == 0}


def is_observation_tower(animation: JsonValue) -> bool:
    if isinstance(animation, dict):
        return animation.get("animationType") == OBSERVATION_TOWER
    return animation == OBSERVATION_TOWER_NUMBER


def json_spinning_frames(car: dict[str, JsonValue], flags: CarFlag) -> int:
    declared = whole_number(car, "spinningNumFrames", 0)
    if declared or CarFlag.SPINNING not in flags:
        return declared
    return COMBINED_SPINNING_FRAMES if CarFlag.SPINNING_WITH_FIXED_BASE in flags else SPINNING_FRAMES


def json_car(car: dict[str, JsonValue]) -> CarSpec:
    flags = json_flags(car, JSON_CAR_FLAGS, CarFlag(0))
    return CarSpec(
        flags=flags,
        group_frames=json_group_frames(car, flags),
        seats=whole_number(car, "numSeats", 0),
        seating_rows=whole_number(car, "numSeatRows", 0),
        vertical_frames_override=whole_number(car, "numVerticalFramesOverride", 0),
        spinning_frames=json_spinning_frames(car, flags),
        is_observation_tower=is_observation_tower(car.get("animation")),
    )


def json_ride(properties: dict[str, JsonValue]) -> RideDetails:
    """Reads a JSON ride; shops and stalls get the single four-sided car OpenRCT2 gives them."""
    names = [name for name in as_list(properties.get("type")) if isinstance(name, str)]
    types = [ride_type_by_identifier(name) for name in names]
    known = [ride_type for ride_type in types if ride_type is not None]
    is_shop = bool(known) and known[0].category == RideCategory.SHOP
    cars = tuple(json_car(car) for car in as_list(properties.get("cars")) if isinstance(car, dict))
    sold = as_list(properties.get("sells")) if is_shop else []
    return ride_details(
        known,
        (SHOP_CAR,) if is_shop else cars,
        TrainFacts(
            minimum_cars=whole_number(properties, "minCarsPerTrain", 1),
            maximum_cars=whole_number(properties, "maxCarsPerTrain", 1),
            default_car=whole_number(properties, "defaultCar", 0),
            sells=tuple(item for item in sold if isinstance(item, str)),
        ),
    )
