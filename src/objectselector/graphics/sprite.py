from dataclasses import dataclass

import numpy as np

from objectselector.graphics.palette import TRANSPARENT_INDEX, IndexArray


@dataclass(frozen=True)
class Sprite:
    """One decoded game image: palette indices (0 is transparent) and the offset from its anchor point."""

    pixels: IndexArray
    x_offset: int
    y_offset: int

    @property
    def width(self) -> int:
        return int(self.pixels.shape[1])

    @property
    def height(self) -> int:
        return int(self.pixels.shape[0])

    @property
    def opaque_pixel_count(self) -> int:
        return int(np.count_nonzero(self.pixels != TRANSPARENT_INDEX))

    @property
    def is_empty(self) -> bool:
        return self.opaque_pixel_count == 0


def empty_sprite() -> Sprite:
    """A zero-size placeholder, matching what OpenRCT2 inserts for images it can't load."""
    return Sprite(pixels=np.zeros((0, 0), dtype=np.uint8), x_offset=0, y_offset=0)
