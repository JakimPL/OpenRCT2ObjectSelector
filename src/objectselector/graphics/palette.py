from enum import StrEnum
from typing import Final

import numpy as np
import numpy.typing as npt

from objectselector.graphics.standard_palette import STANDARD_PALETTE_RGB

PALETTE_SIZE: Final = 256
SHADES_PER_RAMP: Final = 12
TRANSPARENT_INDEX: Final = 0
FIRST_RAMP_INDEX: Final = 10
RAMP_COUNT: Final = 18
PRIMARY_REMAP_START: Final = 243
SECONDARY_REMAP_START: Final = 202
TERTIARY_REMAP_START: Final = 46
ANIMATED_RANGE: Final = range(230, 243)
NO_RAMP: Final = -1
PRIMARY_REMAP_RAMP: Final = RAMP_COUNT

type IndexArray = npt.NDArray[np.uint8]
type ColorArray = npt.NDArray[np.uint8]
type TableArray = npt.NDArray[np.int16]

STANDARD_PALETTE: Final[ColorArray] = np.array(STANDARD_PALETTE_RGB, dtype=np.uint8)


class PaletteIndexKind(StrEnum):
    """What a palette index is used for in the RCT2 palette."""

    TRANSPARENT = "transparent"
    SPECIAL = "special"
    ANIMATED = "animated"
    NORMAL = "normal"
    PRIMARY_REMAP = "primary_remap"
    SECONDARY_REMAP = "secondary_remap"
    TERTIARY_REMAP = "tertiary_remap"


KIND_RANGES: Final[tuple[tuple[range, PaletteIndexKind], ...]] = (
    (range(TRANSPARENT_INDEX, TRANSPARENT_INDEX + 1), PaletteIndexKind.TRANSPARENT),
    (range(1, FIRST_RAMP_INDEX), PaletteIndexKind.SPECIAL),
    (range(PALETTE_SIZE - 1, PALETTE_SIZE), PaletteIndexKind.SPECIAL),
    (ANIMATED_RANGE, PaletteIndexKind.ANIMATED),
    (range(PRIMARY_REMAP_START, PRIMARY_REMAP_START + SHADES_PER_RAMP), PaletteIndexKind.PRIMARY_REMAP),
    (range(SECONDARY_REMAP_START, SECONDARY_REMAP_START + SHADES_PER_RAMP), PaletteIndexKind.SECONDARY_REMAP),
    (range(TERTIARY_REMAP_START, TERTIARY_REMAP_START + SHADES_PER_RAMP), PaletteIndexKind.TERTIARY_REMAP),
    (range(FIRST_RAMP_INDEX, FIRST_RAMP_INDEX + RAMP_COUNT * SHADES_PER_RAMP), PaletteIndexKind.NORMAL),
)


def index_kind(index: int) -> PaletteIndexKind:
    """Classifies a palette index the same way OpenRCT2's image importer does."""
    return next((kind for indices, kind in KIND_RANGES if index in indices), PaletteIndexKind.SPECIAL)


def ramp_of(index: int) -> int:
    """Returns the color ramp an index belongs to, or ``NO_RAMP`` for indices outside the twelve-shade ramps."""
    if PRIMARY_REMAP_START <= index < PRIMARY_REMAP_START + SHADES_PER_RAMP:
        return PRIMARY_REMAP_RAMP
    if FIRST_RAMP_INDEX <= index < FIRST_RAMP_INDEX + RAMP_COUNT * SHADES_PER_RAMP:
        return (index - FIRST_RAMP_INDEX) // SHADES_PER_RAMP
    return NO_RAMP


def shade_of(index: int) -> int:
    """Returns the brightness step (0 darkest, 11 lightest) of an index inside its ramp, or ``NO_RAMP``."""
    ramp = ramp_of(index)
    if ramp == NO_RAMP:
        return NO_RAMP
    start = PRIMARY_REMAP_START if ramp == PRIMARY_REMAP_RAMP else FIRST_RAMP_INDEX + ramp * SHADES_PER_RAMP
    return index - start


def build_table(function_of_index: list[int]) -> TableArray:
    return np.array(function_of_index, dtype=np.int16)


RAMP_TABLE: Final[TableArray] = build_table([ramp_of(index) for index in range(PALETTE_SIZE)])
SHADE_TABLE: Final[TableArray] = build_table([shade_of(index) for index in range(PALETTE_SIZE)])
CHANGEABLE_INDICES: Final[IndexArray] = np.array(
    [
        index
        for index in range(PALETTE_SIZE)
        if index_kind(index)
        not in {
            PaletteIndexKind.TRANSPARENT,
            PaletteIndexKind.SPECIAL,
            PaletteIndexKind.ANIMATED,
            PaletteIndexKind.PRIMARY_REMAP,
        }
    ],
    dtype=np.uint8,
)
