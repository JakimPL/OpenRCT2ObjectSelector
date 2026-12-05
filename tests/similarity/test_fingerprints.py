import numpy as np
import pytest

from objectselector.graphics.sprite import Sprite, empty_sprite
from objectselector.objects.types import ObjectType
from objectselector.similarity.fingerprints import fingerprint, shade_codes

RED_RAMP_START = 58
BLUE_RAMP_START = 130


def block_sprite(ramp_start: int) -> Sprite:
    pixels = np.zeros((12, 10), dtype=np.uint8)
    pixels[2:10, 1:9] = ramp_start + np.arange(8, dtype=np.uint8)[np.newaxis, :]
    pixels[2:4, 1:9] = ramp_start + 11
    return Sprite(pixels=pixels, x_offset=0, y_offset=0)


def test_recolor_shares_shade_but_not_exact_hash() -> None:
    red = fingerprint(ObjectType.SMALL_SCENERY, (block_sprite(RED_RAMP_START),))
    blue = fingerprint(ObjectType.SMALL_SCENERY, (block_sprite(BLUE_RAMP_START),))
    assert red is not None and blue is not None
    assert red.shade == blue.shade
    assert red.exact != blue.exact
    assert red.perceptual == blue.perceptual
    assert red.aspect == pytest.approx(1.0)


def test_object_type_separates_hashes() -> None:
    scenery = fingerprint(ObjectType.SMALL_SCENERY, (block_sprite(RED_RAMP_START),))
    wall = fingerprint(ObjectType.WALL, (block_sprite(RED_RAMP_START),))
    assert scenery is not None and wall is not None
    assert scenery.exact != wall.exact


def test_invisible_objects_have_no_fingerprint() -> None:
    assert fingerprint(ObjectType.SMALL_SCENERY, (empty_sprite(),)) is None


def test_water_matches_by_identity_alone() -> None:
    assert fingerprint(ObjectType.WATER, (block_sprite(RED_RAMP_START),)) is None


def test_special_colors_keep_their_own_codes() -> None:
    codes = shade_codes(np.array([[0, 5, 58, 250]], dtype=np.uint8))
    assert codes.tolist() == [[0, 21, 1, 8]]
