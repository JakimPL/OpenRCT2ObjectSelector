import numpy as np

from objectselector.graphics.palette import STANDARD_PALETTE
from objectselector.graphics.render import RemapColors, apply_remap, remap_table, render_sprite
from objectselector.graphics.sprite import Sprite

COLORS = RemapColors(primary_ramp=4, secondary_ramp=3, tertiary_ramp=17)


def test_remap_sends_each_range_to_its_ramp() -> None:
    table = remap_table(COLORS)
    assert int(table[243]) == 58
    assert int(table[213]) == 57
    assert int(table[46]) == 214
    assert int(table[100]) == 100


def test_apply_remap_keeps_offsets() -> None:
    sprite = Sprite(pixels=np.array([[243, 0]], dtype=np.uint8), x_offset=3, y_offset=4)
    remapped = apply_remap(sprite, remap_table(COLORS))
    assert remapped.pixels.tolist() == [[58, 0]]
    assert (remapped.x_offset, remapped.y_offset) == (3, 4)


def test_render_makes_index_zero_transparent() -> None:
    image = render_sprite(Sprite(pixels=np.array([[0, 20]], dtype=np.uint8), x_offset=0, y_offset=0))
    assert image.getpixel((0, 0)) == (0, 0, 0, 0)
    assert image.getpixel((1, 0)) == (*(int(channel) for channel in STANDARD_PALETTE[20]), 255)
