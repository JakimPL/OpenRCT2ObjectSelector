import numpy as np

from objectselector.graphics.sprite import trimmed


def test_trimming_keeps_only_the_visible_part() -> None:
    pixels = np.zeros((7, 9), dtype=np.uint8)
    pixels[2:5, 2:7] = 30
    assert trimmed(pixels).shape == (3, 5)
    assert trimmed(np.zeros((4, 4), dtype=np.uint8)).size == 0
