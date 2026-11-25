import pytest

from objectselector.objects.cars import (
    CarFlag,
    CarSpec,
    LegacySpriteFlag,
    car_images,
    horizontal_frames,
    legacy_group_frames,
    vertical_frames,
)

WOODEN_COASTER_SPRITES = (
    LegacySpriteFlag.FLAT
    | LegacySpriteFlag.GENTLE_SLOPES
    | LegacySpriteFlag.STEEP_SLOPES
    | LegacySpriteFlag.VERTICAL_SLOPES
    | LegacySpriteFlag.DIAGONAL_SLOPES
    | LegacySpriteFlag.FLAT_BANKED
    | LegacySpriteFlag.FLAT_TO_GENTLE_BANKED
    | LegacySpriteFlag.DIAGONAL_GENTLE_BANKED
    | LegacySpriteFlag.GENTLE_BANKED_TRANSITIONS
    | LegacySpriteFlag.GENTLE_BANKED_TURNS
    | LegacySpriteFlag.FLAT_TO_GENTLE_WHILE_BANKED
    | LegacySpriteFlag.RESTRAINT_ANIMATION
)


def car(flags: CarFlag, group_frames: dict[str, int], *, seating_rows: int) -> CarSpec:
    return CarSpec(
        flags=flags,
        group_frames=group_frames,
        seats=4,
        seating_rows=seating_rows,
        vertical_frames_override=3,
        spinning_frames=8,
        is_observation_tower=False,
    )


def test_wooden_coaster_train_fills_the_image_table_of_the_original_object() -> None:
    """The original wooden coaster train has 2163 images: three previews, then one car with two rows of riders."""
    spec = car(CarFlag(0), legacy_group_frames(WOODEN_COASTER_SPRITES, CarFlag(0)), seating_rows=2)
    (layout,) = car_images((spec,), 3)
    assert layout is not None
    assert (layout.first_image, layout.rotation_frames, layout.frames_per_rotation) == (3, 32, 1)
    assert 3 + layout.image_count == 2163


def test_cars_follow_each_other_and_cars_without_flat_sprites_take_no_images() -> None:
    first = car(CarFlag(0), {"slopeFlat": 4}, seating_rows=1)
    missing = car(CarFlag(0), {}, seating_rows=0)
    second = car(CarFlag.VEHICLE_ANIMATION, {"slopeFlat": 8}, seating_rows=0)
    layouts = car_images((first, missing, second), 3)
    assert layouts[1] is None
    assert layouts[0] is not None and layouts[2] is not None
    assert layouts[0].image_count == 8
    assert (layouts[2].first_image, layouts[2].frames_per_rotation, layouts[2].image_count) == (11, 4, 32)
    assert layouts[2].rotation_image(2) == 19


def test_rotation_frames_depend_on_the_car_and_sprite_flags() -> None:
    assert legacy_group_frames(LegacySpriteFlag.FLAT, CarFlag(0)) == {"slopeFlat": 32}
    assert legacy_group_frames(LegacySpriteFlag.FLAT, CarFlag.SIXTEEN_ROTATION_FRAMES) == {"slopeFlat": 16}
    few = LegacySpriteFlag.FLAT | LegacySpriteFlag.FOUR_ROTATION_FRAMES
    assert legacy_group_frames(few, CarFlag.SIXTEEN_ROTATION_FRAMES) == {"slopeFlat": 4}
    gentle = legacy_group_frames(LegacySpriteFlag.GENTLE_SLOPES, CarFlag.SPINNING_WITH_FIXED_BASE)
    assert gentle == {"slopes12": 4, "slopes25": 4}


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (CarFlag(0), 1),
        (CarFlag.VEHICLE_ANIMATION, 4),
        (CarFlag.VEHICLE_ANIMATION | CarFlag.DODGEM_LIGHTS, 2),
        (CarFlag.SPINNING_WITH_FIXED_BASE, 8),
        (CarFlag.OVERRIDE_VERTICAL_FRAMES | CarFlag.VEHICLE_ANIMATION, 3),
    ],
)
def test_vertical_frames(flags: CarFlag, expected: int) -> None:
    assert vertical_frames(car(flags, {"slopeFlat": 4}, seating_rows=0)) == expected


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (CarFlag(0), 1),
        (CarFlag.SWINGING, 5),
        (CarFlag.SWINGING | CarFlag.WOODEN_WILD_MOUSE_SWING, 3),
        (CarFlag.SWINGING | CarFlag.SUSPENDED_SWING, 7),
        (CarFlag.SWINGING | CarFlag.SUSPENDED_SWING | CarFlag.SLIDE_SWING, 13),
    ],
)
def test_horizontal_frames(flags: CarFlag, expected: int) -> None:
    assert horizontal_frames(car(flags, {"slopeFlat": 4}, seating_rows=0)) == expected
