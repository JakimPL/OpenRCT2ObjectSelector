from typing import Final

from objectselector.graphics.palette import FIRST_RAMP_INDEX, RAMP_COUNT, SHADES_PER_RAMP
from objectselector.graphics.water_palettes import GENERAL_SIZE, GENERAL_START, SET_SIZE

MIDDLE_SHADE: Final = 6
MIDDLE_SET_COLOR: Final = 7
OTHER_INDICES: Final = (226, 227, 228, 229, 240, 241, 242)
LOCKED_INDICES: Final = frozenset((*range(230, 240), *range(243, 246)))
RAMPS: Final = range(RAMP_COUNT)
SHADES: Final = range(SHADES_PER_RAMP)
SET_POSITIONS: Final = range(SET_SIZE)


def general_position(index: int) -> int:
    """Where a game palette index sits in a water object's general palette."""
    return index - GENERAL_START


def ramp_positions(ramp: int) -> range:
    """The general palette positions of one twelve-shade ramp, darkest first."""
    start = general_position(FIRST_RAMP_INDEX + ramp * SHADES_PER_RAMP)
    return range(start, start + SHADES_PER_RAMP)


EDITABLE_POSITIONS: Final = tuple(
    position for position in range(GENERAL_SIZE) if position + GENERAL_START not in LOCKED_INDICES
)
