import io
from typing import Final

import numpy as np

from objectselector.graphics.sprite import Sprite

PIXELS_PREFIX: Final = "pixels_"
OFFSETS_KEY: Final = "offsets"


def encode_views(views: tuple[Sprite, ...]) -> bytes:
    arrays = {f"{PIXELS_PREFIX}{index}": sprite.pixels for index, sprite in enumerate(views)}
    offsets = np.array([[sprite.x_offset, sprite.y_offset] for sprite in views], dtype=np.int32).reshape(-1, 2)
    buffer = io.BytesIO()
    np.savez_compressed(buffer, allow_pickle=False, **arrays, **{OFFSETS_KEY: offsets})
    return buffer.getvalue()


def decode_views(data: bytes) -> tuple[Sprite, ...]:
    with np.load(io.BytesIO(data), allow_pickle=False) as archive:
        offsets: list[list[int]] = np.asarray(archive[OFFSETS_KEY], dtype=np.int32).tolist()
        return tuple(
            Sprite(
                pixels=np.asarray(archive[f"{PIXELS_PREFIX}{index}"], dtype=np.uint8),
                x_offset=x_offset,
                y_offset=y_offset,
            )
            for index, (x_offset, y_offset) in enumerate(offsets)
        )
