from typing import Final

import numpy as np
from pydantic import BaseModel, ConfigDict

from objectselector.graphics.color_maps import COLOR_COUNT, ColorMap
from objectselector.graphics.color_space import rgb_to_hsl
from objectselector.graphics.palette import STANDARD_PALETTE

COLOR_IDENTIFIERS: Final = (
    "black grey white darkPurple lightPurple brightPurple darkBlue lightBlue icyBlue darkWater lightWater "
    "saturatedGreen darkGreen mossGreen brightGreen oliveGreen darkOliveGreen brightYellow yellow darkYellow "
    "lightOrange darkOrange lightBrown saturatedBrown darkBrown salmonPink bordeauxRed saturatedRed brightRed "
    "darkPink brightPink lightPink armyGreen honeyDew tan maroon coralPink forestGreen chartreuse hunterGreen "
    "celadon limeGreen sepia peach periwinkle viridian seafoamGreen violet lavender pastelOrange deepWater "
    "pastelPink umber beige invisible voidBackground gold amber amethyst asparagus brown burntPink cactus caramel "
    "copper crimson darkerWater emerald indigo pesto pineGreen ruby deepBlue silver"
).split()
ORIGINAL_COUNT: Final = 32
HIDDEN_COLORS: Final = frozenset({54, 55})
MIDDLE_SHADE: Final = 6
GREY_SATURATION: Final = 0.12
WING_COLUMNS: Final = 5
WING_ROWS: Final = 4
CHANNEL_SCALE: Final = 255.0


class RideColor(BaseModel):
    """One color players pick for rides and scenery: its game identifier and the palette indices of its shades."""

    model_config = ConfigDict(frozen=True)

    color: int
    identifier: str
    shades: ColorMap


class RideColorTable(BaseModel):
    """The colors laid out as the Colors tab shows them.

    ``original`` holds RollerCoaster Tycoon 2's 32 colors in the game's order, eight to a row. The 40 colors
    OpenRCT2 added sit in two wings of five columns by four rows, ordered by hue: reds, oranges, browns and yellows on
    the left, greens, blues, purples and pinks on the right, each column darkening downward.
    """

    model_config = ConfigDict(frozen=True)

    left: tuple[RideColor, ...]
    original: tuple[RideColor, ...]
    right: tuple[RideColor, ...]


def middle_hsl(shades: ColorMap) -> tuple[float, float, float]:
    """Hue, saturation and lightness of a color's middle shade in the standard palette."""
    hue, saturation, lightness = rgb_to_hsl(STANDARD_PALETTE[shades[MIDDLE_SHADE]].astype(np.float64) / CHANNEL_SCALE)
    return float(hue), float(saturation), float(lightness)


def wing(colors: list[RideColor]) -> tuple[RideColor, ...]:
    """Fills five columns of four colors each, lightest on top, and reads them out row by row."""
    columns = [
        sorted(colors[column * WING_ROWS : (column + 1) * WING_ROWS], key=lambda item: -middle_hsl(item.shades)[2])
        for column in range(WING_COLUMNS)
    ]
    return tuple(columns[column][row] for row in range(WING_ROWS) for column in range(WING_COLUMNS))


def ride_color_table(maps: tuple[ColorMap, ...]) -> RideColorTable:
    """Lays the colors out from the standard palette, so the table keeps its places however a palette is edited."""
    colors = [
        RideColor(color=color, identifier=COLOR_IDENTIFIERS[color], shades=maps[color]) for color in range(COLOR_COUNT)
    ]
    added = [item for item in colors[ORIGINAL_COUNT:] if item.color not in HIDDEN_COLORS]
    added.sort(key=lambda item: (middle_hsl(item.shades)[1] < GREY_SATURATION, middle_hsl(item.shades)[0]))
    half = len(added) // 2
    return RideColorTable(left=wing(added[:half]), original=tuple(colors[:ORIGINAL_COUNT]), right=wing(added[half:]))
