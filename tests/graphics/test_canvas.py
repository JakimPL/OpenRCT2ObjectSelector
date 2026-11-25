import numpy as np

from objectselector.graphics.canvas import Placement, Window, compose
from objectselector.graphics.sprite import Sprite, empty_sprite


def block(value: int, width: int, height: int, x_offset: int, y_offset: int) -> Sprite:
    return Sprite(pixels=np.full((height, width), value, dtype=np.uint8), x_offset=x_offset, y_offset=y_offset)


def test_composition_spans_every_sprite_and_keeps_the_anchor() -> None:
    result = compose((Placement(block(5, 2, 2, -1, -1), 0, 0), Placement(block(7, 2, 1, 0, 0), 3, 4)), None)
    assert (result.x_offset, result.y_offset) == (-1, -1)
    assert result.pixels.shape == (6, 6)
    assert result.pixels[0, 0] == 5
    assert result.pixels[5, 4] == 7
    assert result.pixels[3, 3] == 0


def test_later_sprites_cover_earlier_ones_where_they_are_opaque() -> None:
    top = Sprite(pixels=np.array([[0, 9]], dtype=np.uint8), x_offset=0, y_offset=0)
    result = compose((Placement(block(5, 2, 1, 0, 0), 0, 0), Placement(top, 0, 0)), None)
    assert result.pixels.tolist() == [[5, 9]]


def test_window_keeps_only_what_falls_inside() -> None:
    result = compose((Placement(block(5, 10, 10, 0, 0), -5, -5),), Window(left=0, top=0, width=8, height=8))
    assert result.pixels.shape == (8, 8)
    assert result.pixels[4, 4] == 5
    assert result.pixels[5, 5] == 0


def test_nothing_visible_gives_an_empty_sprite() -> None:
    assert compose((Placement(empty_sprite(), 0, 0),), None).is_empty
