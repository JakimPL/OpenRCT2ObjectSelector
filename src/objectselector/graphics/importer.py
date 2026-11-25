from dataclasses import dataclass
from typing import Final

import numpy as np
import numpy.typing as npt
from PIL import Image

from objectselector.graphics.palette import CHANGEABLE_INDICES, STANDARD_PALETTE, TRANSPARENT_INDEX, IndexArray

ALPHA_THRESHOLD: Final = 128
PALETTED_MODE: Final = "P"
RGBA_MODE: Final = "RGBA"


@dataclass(frozen=True)
class CropBox:
    """The rectangle of a sprite sheet that holds one image; a zero width or height means the whole image."""

    x: int
    y: int
    width: int
    height: int

    def apply(self, image: Image.Image) -> Image.Image:
        if self.width <= 0 or self.height <= 0:
            return image
        return image.crop((self.x, self.y, self.x + self.width, self.y + self.height))


def pack_colors(rgb: npt.NDArray[np.uint8]) -> npt.NDArray[np.uint32]:
    channels = rgb.astype(np.uint32)
    packed = (channels[..., 0] << np.uint32(16)) | (channels[..., 1] << np.uint32(8)) | channels[..., 2]
    return packed.astype(np.uint32)


def unpack_colors(packed: npt.NDArray[np.uint32]) -> npt.NDArray[np.int32]:
    return np.stack([(packed >> 16) & 0xFF, (packed >> 8) & 0xFF, packed & 0xFF], axis=-1).astype(np.int32)


PALETTE_KEYS, PALETTE_FIRST_INDICES = np.unique(pack_colors(STANDARD_PALETTE), return_index=True)
CHANGEABLE_COLORS: Final = STANDARD_PALETTE[CHANGEABLE_INDICES].astype(np.int32)


def nearest_changeable(colors: npt.NDArray[np.uint32]) -> IndexArray:
    differences = unpack_colors(colors)[:, np.newaxis, :] - CHANGEABLE_COLORS[np.newaxis, :, :]
    nearest: IndexArray = CHANGEABLE_INDICES[np.argmin(np.sum(differences**2, axis=2), axis=1)]
    return nearest


def palette_indices_for(colors: npt.NDArray[np.uint32]) -> IndexArray:
    """Finds an exact palette match first, then the nearest color OpenRCT2 lets imported images use."""
    positions = np.minimum(np.searchsorted(PALETTE_KEYS, colors), PALETTE_KEYS.shape[0] - 1)
    exact = PALETTE_KEYS[positions] == colors
    indices = np.empty(colors.shape[0], dtype=np.uint8)
    indices[exact] = PALETTE_FIRST_INDICES[positions[exact]]
    if not np.all(exact):
        indices[~exact] = nearest_changeable(colors[~exact])
    return indices


def quantize(rgba: npt.NDArray[np.uint8]) -> IndexArray:
    """Turns RGBA pixels into palette indices the way OpenRCT2's importer does in its default mode."""
    packed = pack_colors(rgba[..., :3])
    unique_colors, inverse = np.unique(packed, return_inverse=True)
    indices: IndexArray = palette_indices_for(unique_colors)[inverse].reshape(packed.shape)
    indices[rgba[..., 3] < ALPHA_THRESHOLD] = TRANSPARENT_INDEX
    return indices


def import_image(image: Image.Image, crop: CropBox, *, keep_palette: bool) -> IndexArray:
    region = crop.apply(image)
    if keep_palette and region.mode == PALETTED_MODE:
        return np.asarray(region, dtype=np.uint8).copy()
    return quantize(np.asarray(region.convert(RGBA_MODE), dtype=np.uint8))
