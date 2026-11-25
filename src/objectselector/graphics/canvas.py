from dataclasses import dataclass

import numpy as np

from objectselector.graphics.palette import TRANSPARENT_INDEX
from objectselector.graphics.sprite import Sprite, empty_sprite


@dataclass(frozen=True)
class Placement:
    """A sprite drawn with its anchor point at ``x``, ``y``, the way OpenRCT2 draws a sprite at a screen position."""

    sprite: Sprite
    x: int
    y: int

    @property
    def left(self) -> int:
        return self.x + self.sprite.x_offset

    @property
    def top(self) -> int:
        return self.y + self.sprite.y_offset

    @property
    def right(self) -> int:
        return self.left + self.sprite.width

    @property
    def bottom(self) -> int:
        return self.top + self.sprite.height


@dataclass(frozen=True)
class Window:
    """A rectangle of the drawing area; composing into a window keeps only what falls inside it."""

    left: int
    top: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height


def bounding_window(placements: list[Placement]) -> Window:
    left = min(placement.left for placement in placements)
    top = min(placement.top for placement in placements)
    return Window(
        left=left,
        top=top,
        width=max(placement.right for placement in placements) - left,
        height=max(placement.bottom for placement in placements) - top,
    )


def draw(canvas: np.ndarray[tuple[int, int], np.dtype[np.uint8]], window: Window, placement: Placement) -> None:
    left = max(placement.left, window.left)
    top = max(placement.top, window.top)
    right = min(placement.right, window.right)
    bottom = min(placement.bottom, window.bottom)
    if left >= right or top >= bottom:
        return
    source = placement.sprite.pixels[
        top - placement.top : bottom - placement.top, left - placement.left : right - placement.left
    ]
    target = canvas[top - window.top : bottom - window.top, left - window.left : right - window.left]
    opaque = source != TRANSPARENT_INDEX
    target[opaque] = source[opaque]


def compose(placements: tuple[Placement, ...], window: Window | None) -> Sprite:
    """Draws sprites in order onto one sprite; later sprites cover earlier ones.

    The result spans ``window``, or the area the sprites cover when ``window`` is ``None``. Its offsets place
    the shared anchor point, so a composed sprite can be placed again.
    """
    visible = [placement for placement in placements if not placement.sprite.is_empty]
    if not visible:
        return empty_sprite()
    area = window if window is not None else bounding_window(visible)
    canvas = np.zeros((area.height, area.width), dtype=np.uint8)
    for placement in visible:
        draw(canvas, area, placement)
    return Sprite(pixels=canvas, x_offset=area.left, y_offset=area.top)
