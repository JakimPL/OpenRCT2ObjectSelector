from collections.abc import Sequence
from typing import Final

from pydantic import BaseModel, ConfigDict, field_validator

from objectselector.graphics.colors import BLACK, Color
from objectselector.graphics.palette import STANDARD_PALETTE

GENERAL_START: Final = 10
GENERAL_SIZE: Final = 236
SET_SIZE: Final = 15
WEATHER_LEVELS: Final = 3


class WaterPalettes(BaseModel):
    """Every color a water object gives the game.

    ``general`` replaces game palette entries 10 to 245, so it recolors the whole park: land, scenery, windows and
    every ride color. ``waves`` and ``sparkles`` animate moving water, each in normal weather first and then in the
    two darker weather levels.
    """

    model_config = ConfigDict(frozen=True)

    general: tuple[Color, ...]
    waves: tuple[tuple[Color, ...], ...]
    sparkles: tuple[tuple[Color, ...], ...]
    allow_ducks: bool

    @field_validator("general")
    @classmethod
    def check_general(cls, general: tuple[Color, ...]) -> tuple[Color, ...]:
        if len(general) != GENERAL_SIZE:
            raise ValueError(f"the general palette holds {GENERAL_SIZE} colors, not {len(general)}")
        return general

    @field_validator("waves", "sparkles")
    @classmethod
    def check_sets(cls, sets: tuple[tuple[Color, ...], ...]) -> tuple[tuple[Color, ...], ...]:
        if len(sets) != WEATHER_LEVELS or any(len(colors) != SET_SIZE for colors in sets):
            raise ValueError(f"water animates with {WEATHER_LEVELS} sets of {SET_SIZE} colors")
        return sets


def standard_color(index: int) -> Color:
    red, green, blue = STANDARD_PALETTE[index].tolist()
    return red, green, blue


def place_general(start: int, colors: Sequence[Color | None]) -> tuple[Color, ...]:
    """Lays the colors an object gives from ``start`` over the standard palette, the way the game loads them.

    Entries the object leaves out keep the standard color, and unreadable entries (``None``) turn black, as they do
    in OpenRCT2.
    """
    general = [standard_color(index) for index in range(GENERAL_START, GENERAL_START + GENERAL_SIZE)]
    for offset, color in enumerate(colors):
        position = start + offset - GENERAL_START
        if 0 <= position < GENERAL_SIZE:
            general[position] = BLACK if color is None else color
    return tuple(general)


def fill_set(colors: Sequence[Color | None]) -> tuple[Color, ...]:
    """Takes the first colors of an animation set; missing and unreadable entries are drawn black by the game."""
    padded = [*colors[:SET_SIZE], *([None] * (SET_SIZE - len(colors)))]
    return tuple(BLACK if color is None else color for color in padded)
