import io
from typing import Final

import numpy as np

from objectselector.graphics.slots import ImageSlot
from objectselector.graphics.sprite import Sprite
from objectselector.objects.types import ObjectType

PIXELS_PREFIX: Final = "pixels_"
OFFSETS_KEY: Final = "offsets"

FOOTPATH_PREVIEW: Final = (71, 72)
VIEW_INDICES: Final[dict[ObjectType, tuple[int, ...]]] = {
    ObjectType.RIDE: (0, 1, 2),
    ObjectType.SMALL_SCENERY: (0, 1, 2, 3),
    ObjectType.LARGE_SCENERY: (0, 1, 2, 3),
    ObjectType.WALL: (0, 1),
    ObjectType.BANNER: (0, 1),
    ObjectType.FOOTPATH: FOOTPATH_PREVIEW,
    ObjectType.PATH_ADDITION: (0,),
    ObjectType.SCENERY_GROUP: (1,),
    ObjectType.PARK_ENTRANCE: (0, 1, 2),
    ObjectType.WATER: (),
}
DEFAULT_VIEW_INDICES: Final = (0,)


def view_indices(object_type: ObjectType) -> tuple[int, ...]:
    """Image indices that show what an object looks like; for scenery these are its rotations."""
    return VIEW_INDICES.get(object_type, DEFAULT_VIEW_INDICES)


def load_views(object_type: ObjectType, slots: tuple[ImageSlot, ...]) -> tuple[Sprite, ...]:
    return tuple(slots[index].load() for index in view_indices(object_type) if index < len(slots))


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
