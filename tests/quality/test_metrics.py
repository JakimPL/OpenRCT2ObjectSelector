import numpy as np
import pytest

from objectselector.graphics.sprite import Sprite, empty_sprite
from objectselector.quality.metrics import measure

GREY_START = 10
RED_START = 58


def sprite_of(pixels: list[list[int]]) -> Sprite:
    return Sprite(pixels=np.array(pixels, dtype=np.uint8), x_offset=0, y_offset=0)


def test_flat_block_is_smooth() -> None:
    block = sprite_of([[GREY_START + 5] * 4] * 4)
    metrics = measure((block, block))
    assert metrics is not None
    assert metrics.opaque_pixels == 16
    assert metrics.distinct_colors == 1 and metrics.distinct_ramps == 1
    assert metrics.ramp_switch_rate == 0.0 and metrics.shade_roughness == 0.0
    assert metrics.speckle_rate == 0.0 and metrics.stray_pixel_rate == 0.0
    assert metrics.identical_views and metrics.visible_views == 2


def test_checkerboard_of_ramps_is_rough() -> None:
    board = [[GREY_START if (row + column) % 2 else RED_START + 11 for column in range(4)] for row in range(4)]
    metrics = measure((sprite_of(board),))
    assert metrics is not None
    assert metrics.ramp_switch_rate == 1.0
    assert metrics.speckle_rate == 1.0


def test_shade_steps_within_one_ramp() -> None:
    metrics = measure((sprite_of([[GREY_START, GREY_START + 4]]),))
    assert metrics is not None
    assert metrics.shade_roughness == pytest.approx(4.0)


def test_loose_pixels_and_animated_colors_are_counted() -> None:
    pixels = [[GREY_START, GREY_START, 0, 0], [GREY_START, 235, 0, 0], [0, 0, 0, 0], [0, 0, 0, GREY_START]]
    metrics = measure((sprite_of(pixels), empty_sprite()))
    assert metrics is not None
    assert metrics.stray_pixel_rate == pytest.approx(0.2)
    assert metrics.animated_color_rate == pytest.approx(0.2)
    assert metrics.visible_views == 1 and metrics.view_count == 2
    assert not metrics.identical_views


def test_invisible_objects_have_no_metrics() -> None:
    assert measure((empty_sprite(),)) is None
