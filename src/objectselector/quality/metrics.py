from typing import Final

import numpy as np
import numpy.typing as npt
from pydantic import BaseModel, ConfigDict

from objectselector.graphics.palette import (
    NO_RAMP,
    PALETTE_SIZE,
    RAMP_TABLE,
    SHADE_TABLE,
    TRANSPARENT_INDEX,
    IndexArray,
    PaletteIndexKind,
    index_kind,
)
from objectselector.graphics.sprite import Sprite

ANIMATED_INDICES: Final = np.array(
    [index_kind(index) == PaletteIndexKind.ANIMATED for index in range(PALETTE_SIZE)], dtype=np.bool_
)

type BoolArray = npt.NDArray[np.bool_]


class ImageMetrics(BaseModel):
    """Measurements of an object's main view that tell clean pixel art from noisy or converted pictures.

    Rates are fractions between 0 and 1. ``ramp_switch_rate`` counts neighboring pixels from different color ramps,
    ``shade_roughness`` the average brightness step between neighbors of one ramp, and ``speckle_rate`` pixels whose
    color matches none of their four neighbors.
    """

    model_config = ConfigDict(frozen=True)

    opaque_pixels: int
    distinct_colors: int
    distinct_ramps: int
    ramp_switch_rate: float
    shade_roughness: float
    speckle_rate: float
    stray_pixel_rate: float
    animated_color_rate: float
    visible_views: int
    view_count: int
    identical_views: bool


def neighbor_pairs(pixels: IndexArray) -> tuple[IndexArray, IndexArray]:
    """Horizontally and vertically adjacent pixel pairs, flattened into two aligned arrays."""
    first = np.concatenate([pixels[:, :-1].ravel(), pixels[:-1, :].ravel()])
    second = np.concatenate([pixels[:, 1:].ravel(), pixels[1:, :].ravel()])
    return first, second


def ramp_statistics(pixels: IndexArray) -> tuple[float, float]:
    first, second = neighbor_pairs(pixels)
    both_colored = (RAMP_TABLE[first] != NO_RAMP) & (RAMP_TABLE[second] != NO_RAMP)
    if not np.any(both_colored):
        return 0.0, 0.0
    first, second = first[both_colored], second[both_colored]
    same_ramp = RAMP_TABLE[first] == RAMP_TABLE[second]
    switch_rate = float(np.mean(~same_ramp))
    steps = np.abs(SHADE_TABLE[first[same_ramp]] - SHADE_TABLE[second[same_ramp]])
    roughness = float(np.mean(steps)) if steps.size else 0.0
    return switch_rate, roughness


def padded(pixels: IndexArray) -> IndexArray:
    return np.pad(pixels, 1, constant_values=TRANSPARENT_INDEX)


def speckle_rate(pixels: IndexArray, opaque: BoolArray) -> float:
    """Share of opaque pixels whose color differs from all four direct neighbors."""
    frame = padded(pixels)
    center = frame[1:-1, 1:-1]
    lonely = (
        (frame[:-2, 1:-1] != center)
        & (frame[2:, 1:-1] != center)
        & (frame[1:-1, :-2] != center)
        & (frame[1:-1, 2:] != center)
    )
    return float(np.mean(lonely[opaque]))


def stray_pixel_rate(opaque: BoolArray) -> float:
    """Share of opaque pixels with no opaque pixel among their eight neighbors."""
    frame = np.pad(opaque, 1)
    neighbors = np.zeros(opaque.shape, dtype=np.int8)
    for row in (-1, 0, 1):
        for column in (-1, 0, 1):
            if (row, column) != (0, 0):
                neighbors += frame[1 + row : frame.shape[0] - 1 + row, 1 + column : frame.shape[1] - 1 + column]
    return float(np.mean(neighbors[opaque] == 0))


def views_identical(views: tuple[Sprite, ...]) -> bool:
    visible = [sprite for sprite in views if not sprite.is_empty]
    if len(visible) < 2:
        return False
    first = visible[0].pixels
    return all(sprite.pixels.shape == first.shape and np.array_equal(sprite.pixels, first) for sprite in visible[1:])


def measure(views: tuple[Sprite, ...]) -> ImageMetrics | None:
    """Measures the first visible view; objects with nothing visible have no image metrics."""
    sprite = next((view for view in views if not view.is_empty), None)
    if sprite is None:
        return None
    pixels = sprite.pixels
    opaque = pixels != TRANSPARENT_INDEX
    colors = pixels[opaque]
    switch_rate, roughness = ramp_statistics(pixels)
    ramps = RAMP_TABLE[colors]
    return ImageMetrics(
        opaque_pixels=int(colors.size),
        distinct_colors=int(np.unique(colors).size),
        distinct_ramps=int(np.unique(ramps[ramps != NO_RAMP]).size),
        ramp_switch_rate=switch_rate,
        shade_roughness=roughness,
        speckle_rate=speckle_rate(pixels, opaque),
        stray_pixel_rate=stray_pixel_rate(opaque),
        animated_color_rate=float(np.mean(ANIMATED_INDICES[colors])),
        visible_views=sum(not view.is_empty for view in views),
        view_count=len(views),
        identical_views=views_identical(views),
    )
