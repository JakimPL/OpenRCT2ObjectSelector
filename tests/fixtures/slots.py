import numpy as np
import pytest

from objectselector.graphics.slots import DeferredSlot, ImageSlot
from objectselector.graphics.sprite import Sprite

FIRST_VALUE = 10
TILE_WIDTH = 64
TILE_HEIGHT = 32
SLOT_COUNT = 170


def value_of(index: int) -> int:
    """The palette index that fills image ``index`` of the ``slots`` fixture."""
    return FIRST_VALUE + index


def numbered_slot(index: int) -> ImageSlot:
    pixels = np.full((TILE_HEIGHT, TILE_WIDTH), value_of(index), dtype=np.uint8)
    return DeferredSlot(loader=lambda: Sprite(pixels=pixels, x_offset=0, y_offset=0))


@pytest.fixture
def slots() -> tuple[ImageSlot, ...]:
    """An image table of tile-sized images, each filled with its own palette index."""
    return tuple(numbered_slot(index) for index in range(SLOT_COUNT))
