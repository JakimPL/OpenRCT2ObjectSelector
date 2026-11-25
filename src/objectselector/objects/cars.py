from dataclasses import dataclass
from enum import IntFlag
from typing import Final

SPRITE_GROUPS: Final = (
    "slopeFlat",
    "slopes12",
    "slopes25",
    "slopes42",
    "slopes60",
    "slopes75",
    "slopes90",
    "slopesLoop",
    "slopeInverted",
    "slopes8",
    "slopes16",
    "slopes50",
    "flatBanked22",
    "flatBanked45",
    "flatBanked67",
    "flatBanked90",
    "inlineTwists",
    "slopes12Banked22",
    "slopes8Banked22",
    "slopes25Banked22",
    "slopes8Banked45",
    "slopes16Banked22",
    "slopes16Banked45",
    "slopes25Banked45",
    "slopes12Banked45",
    "slopes25Banked67",
    "slopes25Banked90",
    "slopes25InlineTwists",
    "slopes42Banked22",
    "slopes42Banked45",
    "slopes42Banked67",
    "slopes42Banked90",
    "slopes60Banked22",
    "slopes50Banked45",
    "slopes50Banked67",
    "slopes50Banked90",
    "corkscrews",
    "restraintAnimation",
    "curvedLiftHillUp",
    "curvedLiftHillDown",
)
SPRITE_GROUP_MULTIPLIERS: Final = (
    *(1, 2, 2, 2, 2, 2, 2, 10, 1, 2, 2, 2, 2, 2, 2, 2, 6, 4, 4, 4),
    *(4, 4, 4, 4, 4, 4, 4, 12, 4, 4, 4, 4, 4, 4, 4, 4, 20, 3, 1, 1),
)
FLAT_GROUP: Final = "slopeFlat"
FULL_ROTATION_FRAMES: Final = 32
HALF_ROTATION_FRAMES: Final = 16
FEW_ROTATION_FRAMES: Final = 4
SPINNING_FRAMES: Final = 8
COMBINED_SPINNING_FRAMES: Final = 32


class CarFlag(IntFlag):
    """The car flags that decide how many images a car has, at OpenRCT2's bit positions."""

    DODGEM_LIGHTS = 1 << 7
    SIXTEEN_ROTATION_FRAMES = 1 << 11
    OVERRIDE_VERTICAL_FRAMES = 1 << 12
    SPINNING_WITH_FIXED_BASE = 1 << 14
    SWINGING = 1 << 17
    SPINNING = 1 << 18
    SUSPENDED_SWING = 1 << 21
    VEHICLE_ANIMATION = 1 << 23
    WOODEN_WILD_MOUSE_SWING = 1 << 25
    SLIDE_SWING = 1 << 27


class LegacySpriteFlag(IntFlag):
    """The sprite sets a DAT car declares; each stands for one or more sprite groups."""

    FLAT = 1 << 0
    GENTLE_SLOPES = 1 << 1
    STEEP_SLOPES = 1 << 2
    VERTICAL_SLOPES = 1 << 3
    DIAGONAL_SLOPES = 1 << 4
    FLAT_BANKED = 1 << 5
    INLINE_TWISTS = 1 << 6
    FLAT_TO_GENTLE_BANKED = 1 << 7
    DIAGONAL_GENTLE_BANKED = 1 << 8
    GENTLE_BANKED_TRANSITIONS = 1 << 9
    GENTLE_BANKED_TURNS = 1 << 10
    FLAT_TO_GENTLE_WHILE_BANKED = 1 << 11
    CORKSCREWS = 1 << 12
    RESTRAINT_ANIMATION = 1 << 13
    CURVED_LIFT_HILL = 1 << 14
    FOUR_ROTATION_FRAMES = 1 << 15


@dataclass(frozen=True)
class CarSpec:
    """What a ride object says about one car, as far as it decides the car's images.

    ``group_frames`` gives the number of rotation frames of each sprite group the car has.
    """

    flags: CarFlag
    group_frames: dict[str, int]
    seats: int
    seating_rows: int
    vertical_frames_override: int
    spinning_frames: int
    is_observation_tower: bool

    @property
    def has_images(self) -> bool:
        return self.group_frames.get(FLAT_GROUP, 0) > 0


@dataclass(frozen=True)
class CarImages:
    """Where one car's images sit in the ride's image table."""

    first_image: int
    rotation_frames: int
    frames_per_rotation: int
    image_count: int

    def rotation_image(self, rotation: int) -> int:
        """The image of the car on flat track at one of its rotation frames."""
        return self.first_image + rotation * self.frames_per_rotation


def legacy_group_frames(sprite_flags: LegacySpriteFlag, car_flags: CarFlag) -> dict[str, int]:
    """Turns a DAT car's sprite sets into rotation frames per sprite group, as OpenRCT2 does on loading."""
    base = HALF_ROTATION_FRAMES if CarFlag.SIXTEEN_ROTATION_FRAMES in car_flags else FULL_ROTATION_FRAMES
    if LegacySpriteFlag.FOUR_ROTATION_FRAMES in sprite_flags:
        base = FEW_ROTATION_FRAMES
    gentle = FEW_ROTATION_FRAMES if CarFlag.SPINNING_WITH_FIXED_BASE in car_flags else base
    sets: tuple[tuple[LegacySpriteFlag, dict[str, int]], ...] = (
        (LegacySpriteFlag.FLAT, {"slopeFlat": base}),
        (LegacySpriteFlag.GENTLE_SLOPES, {"slopes12": 4, "slopes25": gentle}),
        (LegacySpriteFlag.STEEP_SLOPES, {"slopes42": 8, "slopes60": base}),
        (LegacySpriteFlag.VERTICAL_SLOPES, {"slopes75": 4, "slopes90": base, "slopesLoop": 4, "slopeInverted": 4}),
        (LegacySpriteFlag.DIAGONAL_SLOPES, {"slopes8": 4, "slopes16": 4, "slopes50": 4}),
        (LegacySpriteFlag.FLAT_BANKED, {"flatBanked22": 8, "flatBanked45": base}),
        (LegacySpriteFlag.INLINE_TWISTS, {"flatBanked67": 4, "flatBanked90": 4, "inlineTwists": 4}),
        (LegacySpriteFlag.FLAT_TO_GENTLE_BANKED, {"slopes12Banked22": base}),
        (LegacySpriteFlag.DIAGONAL_GENTLE_BANKED, {"slopes8Banked22": 4}),
        (LegacySpriteFlag.GENTLE_BANKED_TRANSITIONS, {"slopes25Banked22": 4}),
        (LegacySpriteFlag.GENTLE_BANKED_TURNS, {"slopes25Banked45": base}),
        (LegacySpriteFlag.FLAT_TO_GENTLE_WHILE_BANKED, {"slopes12Banked45": 4}),
        (LegacySpriteFlag.CORKSCREWS, {"corkscrews": 4}),
        (LegacySpriteFlag.RESTRAINT_ANIMATION, {"restraintAnimation": 4}),
        (LegacySpriteFlag.CURVED_LIFT_HILL, {"curvedLiftHillUp": base}),
    )
    frames: dict[str, int] = {}
    for flag, groups in sets:
        if flag in sprite_flags:
            frames.update(groups)
    return frames


def vertical_frames(car: CarSpec) -> int:
    if CarFlag.OVERRIDE_VERTICAL_FRAMES in car.flags:
        return car.vertical_frames_override
    if CarFlag.SPINNING_WITH_FIXED_BASE in car.flags:
        return car.spinning_frames
    if CarFlag.VEHICLE_ANIMATION in car.flags and not car.is_observation_tower:
        return 2 if CarFlag.DODGEM_LIGHTS in car.flags else 4
    return 1


def horizontal_frames(car: CarSpec) -> int:
    if CarFlag.SWINGING not in car.flags:
        return 1
    suspended = CarFlag.SUSPENDED_SWING in car.flags
    slide = CarFlag.SLIDE_SWING in car.flags
    if suspended and slide:
        return 13
    if suspended or slide:
        return 7
    return 3 if CarFlag.WOODEN_WILD_MOUSE_SWING in car.flags else 5


def car_images(cars: tuple[CarSpec, ...], first_image: int) -> tuple[CarImages | None, ...]:
    """Lays the cars' images out in order, each car followed by one copy of its images per row of riders.

    Cars that declare no flat-track sprites take no images and get ``None``.
    """
    layouts: list[CarImages | None] = []
    position = first_image
    for car in cars:
        if not car.has_images:
            layouts.append(None)
            continue
        frames = vertical_frames(car) * horizontal_frames(car)
        body = sum(
            frames * car.group_frames.get(group, 0) * multiplier
            for group, multiplier in zip(SPRITE_GROUPS, SPRITE_GROUP_MULTIPLIERS, strict=True)
        )
        total = body * (1 + car.seating_rows)
        layouts.append(
            CarImages(
                first_image=position,
                rotation_frames=car.group_frames[FLAT_GROUP],
                frames_per_rotation=frames,
                image_count=total,
            )
        )
        position += total
    return tuple(layouts)
