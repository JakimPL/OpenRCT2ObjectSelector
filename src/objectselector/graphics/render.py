from dataclasses import dataclass
from typing import Final

import numpy as np
from PIL import Image

from objectselector.graphics.palette import (
    FIRST_RAMP_INDEX,
    PALETTE_SIZE,
    PRIMARY_REMAP_START,
    SECONDARY_REMAP_START,
    SHADES_PER_RAMP,
    STANDARD_PALETTE,
    TERTIARY_REMAP_START,
    TRANSPARENT_INDEX,
    IndexArray,
)
from objectselector.graphics.sprite import Sprite

OPAQUE: Final = 255
RGBA_CHANNELS: Final = 4


@dataclass(frozen=True)
class RemapColors:
    """Palette ramps that stand in for the player-chosen primary, secondary and tertiary colors."""

    primary_ramp: int
    secondary_ramp: int
    tertiary_ramp: int


def ramp_start(ramp: int) -> int:
    return FIRST_RAMP_INDEX + ramp * SHADES_PER_RAMP


def remap_table(colors: RemapColors) -> IndexArray:
    """Builds a 256-entry lookup that sends each remap range to the shades of the chosen ramp."""
    table = np.arange(PALETTE_SIZE, dtype=np.uint8)
    for source_start, ramp in (
        (TERTIARY_REMAP_START, colors.tertiary_ramp),
        (SECONDARY_REMAP_START, colors.secondary_ramp),
        (PRIMARY_REMAP_START, colors.primary_ramp),
    ):
        target_start = ramp_start(ramp)
        table[source_start : source_start + SHADES_PER_RAMP] = np.arange(
            target_start, target_start + SHADES_PER_RAMP, dtype=np.uint8
        )
    return table


def apply_remap(sprite: Sprite, table: IndexArray) -> Sprite:
    return Sprite(pixels=table[sprite.pixels], x_offset=sprite.x_offset, y_offset=sprite.y_offset)


def to_rgba(pixels: IndexArray) -> Image.Image:
    rgba = np.zeros((*pixels.shape, RGBA_CHANNELS), dtype=np.uint8)
    rgba[..., :3] = STANDARD_PALETTE[pixels]
    rgba[..., 3] = np.where(pixels == TRANSPARENT_INDEX, 0, OPAQUE)
    return Image.fromarray(rgba, mode="RGBA")


def render_sprite(sprite: Sprite) -> Image.Image:
    return to_rgba(sprite.pixels)
