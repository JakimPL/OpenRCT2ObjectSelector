import hashlib
from typing import Final

import numpy as np
import numpy.typing as npt
from PIL import Image
from pydantic import BaseModel, ConfigDict

from objectselector.graphics.palette import NO_RAMP, SHADE_TABLE, SHADES_PER_RAMP, TRANSPARENT_INDEX, IndexArray
from objectselector.graphics.sprite import Sprite
from objectselector.objects.types import ObjectType

HASH_SIDE: Final = 8
SPECIAL_CODE_BASE: Final = 16
BACKGROUND_LEVEL: Final = -4.0
MASK_THRESHOLD: Final = 0.5
GRAYSCALE_MODE: Final = "F"
IDENTITY_ONLY_TYPES: Final = frozenset({ObjectType.WATER})

type CodeArray = npt.NDArray[np.uint16]
type FloatArray = npt.NDArray[np.float32]


class Fingerprint(BaseModel):
    """Hashes that compare objects at three strengths: identical pixels, identical shapes and shading, and look-alike.

    ``shade`` ignores which color ramp a pixel uses, so recolored copies of one sprite share it. ``perceptual`` is a
    difference hash of the shading plus an outline hash, compared by Hamming distance.
    """

    model_config = ConfigDict(frozen=True)

    exact: str
    shade: str
    perceptual: str
    aspect: float


def shade_codes(pixels: IndexArray) -> CodeArray:
    """Replaces each palette index with its brightness step; special colors keep a code of their own."""
    shades = SHADE_TABLE[pixels]
    codes = np.where(shades == NO_RAMP, SPECIAL_CODE_BASE + pixels.astype(np.int16), shades + 1)
    codes[pixels == TRANSPARENT_INDEX] = 0
    return codes.astype(np.uint16)


def digest(parts: list[bytes]) -> str:
    hasher = hashlib.blake2b(digest_size=16)
    for part in parts:
        hasher.update(len(part).to_bytes(4, "little"))
        hasher.update(part)
    return hasher.hexdigest()


def shape_bytes(sprite: Sprite) -> bytes:
    return sprite.width.to_bytes(4, "little") + sprite.height.to_bytes(4, "little")


def exact_digest(object_type: ObjectType, views: tuple[Sprite, ...]) -> str:
    parts = [object_type.value.encode()]
    for sprite in views:
        parts += [shape_bytes(sprite), sprite.pixels.tobytes()]
    return digest(parts)


def shade_digest(object_type: ObjectType, views: tuple[Sprite, ...]) -> str:
    parts = [object_type.value.encode()]
    for sprite in views:
        parts += [shape_bytes(sprite), shade_codes(sprite.pixels).tobytes()]
    return digest(parts)


def trimmed(pixels: IndexArray) -> IndexArray:
    rows = np.flatnonzero(np.any(pixels != TRANSPARENT_INDEX, axis=1))
    columns = np.flatnonzero(np.any(pixels != TRANSPARENT_INDEX, axis=0))
    return pixels[rows[0] : rows[-1] + 1, columns[0] : columns[-1] + 1]


def resized(values: FloatArray, width: int, height: int) -> FloatArray:
    image = Image.fromarray(values.astype(np.float32), mode=GRAYSCALE_MODE)
    return np.asarray(image.resize((width, height), Image.Resampling.BOX), dtype=np.float32)


def bits_to_hex(bits: npt.NDArray[np.bool_]) -> str:
    return np.packbits(bits.astype(np.uint8)).tobytes().hex()


def perceptual_digest(sprite: Sprite) -> str:
    """A 64-bit difference hash of shading next to a 64-bit outline hash, as 32 hex digits."""
    pixels = trimmed(sprite.pixels)
    shades = SHADE_TABLE[pixels].astype(np.float32)
    opaque = pixels != TRANSPARENT_INDEX
    levels = np.where(opaque & (shades != NO_RAMP), shades / SHADES_PER_RAMP, BACKGROUND_LEVEL / SHADES_PER_RAMP)
    gradient = resized(levels.astype(np.float32), HASH_SIDE + 1, HASH_SIDE)
    outline = resized(opaque.astype(np.float32), HASH_SIDE, HASH_SIDE)
    difference_bits = (gradient[:, 1:] > gradient[:, :-1]).ravel()
    outline_bits = (outline > MASK_THRESHOLD).ravel()
    return bits_to_hex(np.concatenate([difference_bits, outline_bits]))


def fingerprint(object_type: ObjectType, views: tuple[Sprite, ...]) -> Fingerprint | None:
    """Fingerprints an object from its views; objects with nothing visible get none.

    Water objects match by identity alone: their preview shows only the wave colors, while each one recolors the
    whole park, so two waters with the same waves are still different palettes.
    """
    visible = next((sprite for sprite in views if not sprite.is_empty), None)
    if visible is None or object_type in IDENTITY_ONLY_TYPES:
        return None
    pixels = trimmed(visible.pixels)
    return Fingerprint(
        exact=exact_digest(object_type, views),
        shade=shade_digest(object_type, views),
        perceptual=perceptual_digest(visible),
        aspect=pixels.shape[1] / pixels.shape[0],
    )
